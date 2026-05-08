import React, { useState } from 'react';

const FileSave = ({ data, prevStep }) => {
  const [downloadStatus, setDownloadStatus] = useState('');
  const [isGenerating, setIsGenerating] = useState(false);

  const { year, month, trainSets, assignmentResults, dmData, cleaningDays, evaporatorDays, holidays } = data;

  const getDaysInMonth = (year, month) => {
    return new Date(year, month, 0).getDate();
  };

  const getCellColor = (value) => {
    if (!value) return null;

    const cellColors = {
      'D': { background: '#000000', color: '#FFFFFF' }, // 검정
      'D/C': { background: '#FF0000', color: '#FFFFFF' }, // 빨강
      'D/F': { background: '#0000FF', color: '#FFFFFF' }, // 파랑
      'D/U': { background: '#0000FF', color: '#FFFFFF' }, // 파랑
      'D/C/F': { background: '#FF0000', color: '#FFFFFF' } // 빨강
    };

    return cellColors[value] || null;
  };

  const generateExcelFile = async () => {
    setIsGenerating(true);
    setDownloadStatus('Excel 파일을 생성하는 중...');

    try {
      const { default: XLSX } = await import('xlsx');
      const { saveAs } = await import('file-saver');

      // Create workbook
      const workbook = XLSX.utils.book_new();

      // Create worksheet with proper dimensions
      const daysInMonth = getDaysInMonth(year, month);
      const worksheet = {};

      // Set up the basic structure
      const maxRow = 31; // Up to row 31 for monthly data
      const maxCol = 33; // Up to column 33 (AE)

      // Initialize empty cells
      for (let row = 0; row <= maxRow; row++) {
        for (let col = 0; col <= maxCol; col++) {
          const cellAddress = XLSX.utils.encode_cell({ r: row, c: col });
          worksheet[cellAddress] = { t: 's', v: '' };
        }
      }

      // Header row with dates
      for (let day = 1; day <= daysInMonth; day++) {
        const cellAddress = XLSX.utils.encode_cell({ r: 7, c: 2 + day });
        worksheet[cellAddress] = { t: 'n', v: day };
      }

      // Fill D/M inspection data (rows 8-24, columns 3-33)
      for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
        const row = 7 + trainSet; // Row 8 = index 7

        // Train set label
        const labelAddress = XLSX.utils.encode_cell({ r: row, c: 0 });
        worksheet[labelAddress] = { t: 's', v: `편성${trainSet}` };

        // Fill daily inspection data
        for (let day = 1; day <= daysInMonth; day++) {
          const col = 2 + day; // Column 3 = index 2
          const cellAddress = XLSX.utils.encode_cell({ r: row, c: col });

          // Get D/M data if available
          let cellValue = '';
          if (dmData && dmData[trainSet] && dmData[trainSet][day]) {
            cellValue = dmData[trainSet][day];
          }

          worksheet[cellAddress] = {
            t: 's',
            v: cellValue,
            s: getCellColor(cellValue) ? {
              fill: {
                fgColor: { rgb: getCellColor(cellValue).background.replace('#', '') }
              },
              font: {
                color: { rgb: getCellColor(cellValue).color.replace('#', '') }
              }
            } : undefined
          };
        }
      }

      // Add cleaning schedule data (rows 27-31)
      const scheduleRows = [
        { row: 27, label: '대청소' },
        { row: 28, label: '하부청소' },
        { row: 29, label: '공기질' },
        { row: 30, label: '증발기' },
        { row: 31, label: '냉방필터' }
      ];

      scheduleRows.forEach(({ row, label }) => {
        // Label column
        const labelAddress = XLSX.utils.encode_cell({ r: row - 1, c: 0 });
        worksheet[labelAddress] = { t: 's', v: label };

        // Fill schedule data
        for (let day = 1; day <= daysInMonth; day++) {
          const col = 2 + day;
          const cellAddress = XLSX.utils.encode_cell({ r: row - 1, c: col });
          let cellValue = '';

          switch (label) {
            case '대청소':
              if (assignmentResults) {
                const assignedTrainSets = [];
                for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
                  if (assignmentResults.general[trainSet] && assignmentResults.general[trainSet].includes(day)) {
                    assignedTrainSets.push(trainSet);
                  }
                }
                cellValue = assignedTrainSets.length > 0 ? assignedTrainSets.join(',') : '';
              }
              break;

            case '하부청소':
              cellValue = cleaningDays.includes(day) ? 'O' : '';
              break;

            case '증발기':
              cellValue = evaporatorDays.includes(day) ? 'O' : '';
              break;

            case '냉방필터':
              if (assignmentResults) {
                const assignedTrainSets = [];
                for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
                  if (assignmentResults.cooling[trainSet] && assignmentResults.cooling[trainSet].includes(day)) {
                    assignedTrainSets.push(trainSet);
                  }
                }
                cellValue = assignedTrainSets.length > 0 ? assignedTrainSets.join(',') : '';
              }
              break;

            default:
              cellValue = '';
          }

          worksheet[cellAddress] = { t: 's', v: cellValue };
        }
      });

      // Set worksheet range
      worksheet['!ref'] = XLSX.utils.encode_range({
        s: { c: 0, r: 0 },
        e: { c: maxCol, r: maxRow }
      });

      // Add worksheet to workbook
      XLSX.utils.book_append_sheet(workbook, worksheet, `${year}년${month}월`);

      // Generate buffer
      const excelBuffer = XLSX.write(workbook, { bookType: 'xlsx', type: 'array' });

      // Create blob and download
      const blob = new Blob([excelBuffer], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
      const fileName = `전동차청소계획_${year}년${month}월.xlsx`;

      saveAs(blob, fileName);

      setDownloadStatus(`파일이 성공적으로 다운로드되었습니다: ${fileName}`);

    } catch (error) {
      console.error('Excel generation error:', error);
      setDownloadStatus('Excel 파일 생성 중 오류가 발생했습니다: ' + error.message);
    } finally {
      setIsGenerating(false);
    }
  };

  const generateSummaryReport = () => {
    if (!assignmentResults) return null;

    const summary = {
      totalGeneral: 0,
      totalCooling: 0,
      trainSetDetails: []
    };

    for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
      const generalDays = assignmentResults.general[trainSet] || [];
      const coolingDays = assignmentResults.cooling[trainSet] || [];

      summary.totalGeneral += generalDays.length;
      summary.totalCooling += coolingDays.length;

      summary.trainSetDetails.push({
        trainSet,
        generalDays: generalDays.sort((a, b) => a - b),
        coolingDays: coolingDays.sort((a, b) => a - b),
        total: generalDays.length + coolingDays.length
      });
    }

    return summary;
  };

  const summary = generateSummaryReport();

  return (
    <div>
      <div className="form-section">
        <h2>💾 Excel 파일 저장</h2>
        <p style={{ color: '#b3b3b3', marginBottom: '1.5rem' }}>
          생성된 청소계획을 Excel 파일로 다운로드하세요.
        </p>

        {/* File Generation */}
        <div style={{ marginBottom: '2rem' }}>
          <h3 style={{ color: '#FF6B35', marginBottom: '1rem' }}>📁 파일 다운로드</h3>

          <div style={{
            background: 'linear-gradient(135deg, #152238 0%, #1a2b3d 100%)',
            padding: '2rem',
            borderRadius: '12px',
            border: '1px solid #2a3b4f',
            textAlign: 'center',
            marginBottom: '1rem'
          }}>
            <div style={{ fontSize: '3rem', marginBottom: '1rem', color: '#FF6B35' }}>
              📊
            </div>
            <h4 style={{ color: '#FF6B35', marginBottom: '0.5rem' }}>
              전동차청소계획_{year}년{month}월.xlsx
            </h4>
            <p style={{ color: '#b3b3b3', marginBottom: '1.5rem' }}>
              완성된 청소계획이 포함된 Excel 파일을 다운로드하세요.
            </p>

            <button
              className={`btn ${isGenerating ? 'btn-secondary' : 'btn-primary'}`}
              onClick={generateExcelFile}
              disabled={isGenerating}
              style={{ minWidth: '200px' }}
            >
              {isGenerating ? (
                <>
                  <div className="spinner" style={{ width: '16px', height: '16px', marginRight: '0.5rem' }}></div>
                  생성 중...
                </>
              ) : (
                <>
                  📥 Excel 파일 다운로드
                </>
              )}
            </button>
          </div>

          {downloadStatus && (
            <div className={`alert ${downloadStatus.includes('성공') ? 'alert-success' : 'alert-error'}`}>
              {downloadStatus}
            </div>
          )}
        </div>

        {/* File Structure Info */}
        <div style={{ marginBottom: '2rem' }}>
          <h3 style={{ color: '#FF6B35', marginBottom: '1rem' }}>📋 파일 구조 정보</h3>

          <div className="data-table">
            <table style={{ width: '100%' }}>
              <thead>
                <tr>
                  <th>영역</th>
                  <th>행 범위</th>
                  <th>내용</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>편성 데이터</td>
                  <td>8-24행</td>
                  <td>편성1-17의 D/M 검수 일정</td>
                </tr>
                <tr>
                  <td>대청소</td>
                  <td>27행</td>
                  <td>대청소 배정 편성</td>
                </tr>
                <tr>
                  <td>하부청소</td>
                  <td>28행</td>
                  <td>하부청소 시행일</td>
                </tr>
                <tr>
                  <td>공기질</td>
                  <td>29행</td>
                  <td>공기질 점검일</td>
                </tr>
                <tr>
                  <td>증발기</td>
                  <td>30행</td>
                  <td>증발기 청소일</td>
                </tr>
                <tr>
                  <td>냉방필터</td>
                  <td>31행</td>
                  <td>냉방필터 교체 배정 편성</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        {/* Summary Report */}
        {summary && (
          <div style={{ marginBottom: '2rem' }}>
            <h3 style={{ color: '#FF6B35', marginBottom: '1rem' }}>📊 배정 요약</h3>

            <div className="form-row" style={{ marginBottom: '1.5rem' }}>
              <div className="alert alert-info">
                <span>🧹</span>
                <div>
                  <strong>대청소:</strong> 총 {summary.totalGeneral}회 배정
                </div>
              </div>
              <div className="alert alert-info">
                <span>❄️</span>
                <div>
                  <strong>냉방필터:</strong> 총 {summary.totalCooling}회 배정
                </div>
              </div>
              <div className="alert alert-info">
                <span>🚂</span>
                <div>
                  <strong>편성수:</strong> {trainSets}개 편성
                </div>
              </div>
            </div>

            <div className="data-table">
              <table style={{ width: '100%' }}>
                <thead>
                  <tr>
                    <th>편성</th>
                    <th>대청소</th>
                    <th>냉방필터</th>
                    <th>총 배정</th>
                  </tr>
                </thead>
                <tbody>
                  {summary.trainSetDetails.map((detail) => (
                    <tr key={detail.trainSet}>
                      <td><strong>{detail.trainSet}편성</strong></td>
                      <td>
                        {detail.generalDays.length > 0
                          ? detail.generalDays.join(', ') + '일'
                          : '-'
                        }
                      </td>
                      <td>
                        {detail.coolingDays.length > 0
                          ? detail.coolingDays.join(', ') + '일'
                          : '-'
                        }
                      </td>
                      <td>{detail.total}회</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Color Legend */}
        <div style={{ marginBottom: '2rem' }}>
          <h3 style={{ color: '#FF6B35', marginBottom: '1rem' }}>🎨 셀 색상 코드</h3>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
            gap: '1rem'
          }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{
                width: '30px',
                height: '20px',
                backgroundColor: '#000000',
                color: '#FFFFFF',
                fontSize: '0.7rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '2px'
              }}>D</div>
              <span>일상점검</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{
                width: '30px',
                height: '20px',
                backgroundColor: '#FF0000',
                color: '#FFFFFF',
                fontSize: '0.7rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '2px'
              }}>D/C</div>
              <span>일상+압축기</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{
                width: '30px',
                height: '20px',
                backgroundColor: '#0000FF',
                color: '#FFFFFF',
                fontSize: '0.7rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '2px'
              }}>D/F</div>
              <span>일상+필터</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{
                width: '30px',
                height: '20px',
                backgroundColor: '#0000FF',
                color: '#FFFFFF',
                fontSize: '0.7rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '2px'
              }}>D/U</div>
              <span>일상+하부</span>
            </div>
            <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <div style={{
                width: '40px',
                height: '20px',
                backgroundColor: '#FF0000',
                color: '#FFFFFF',
                fontSize: '0.7rem',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                borderRadius: '2px'
              }}>D/C/F</div>
              <span>일상+압축기+필터</span>
            </div>
          </div>
        </div>

        <div className="btn-group">
          <button className="btn btn-secondary" onClick={prevStep}>
            ← 이전 단계
          </button>
          <button
            className="btn btn-outline"
            onClick={() => window.location.reload()}
          >
            🔄 새 계획 작성
          </button>
        </div>
      </div>
    </div>
  );
};

export default FileSave;