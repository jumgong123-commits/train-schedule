import React, { useState, useEffect } from 'react';

const CalendarSettings = ({ data, updateData, nextStep, prevStep }) => {
  const [cleaningDays, setCleaningDays] = useState(data.cleaningDays || []);
  const [evaporatorDays, setEvaporatorDays] = useState(data.evaporatorDays || []);
  const [fileUploaded, setFileUploaded] = useState(!!data.dmData);
  const [uploadStatus, setUploadStatus] = useState('');

  const { year, month, holidays } = data;

  // Generate calendar days
  const generateCalendarDays = () => {
    const firstDay = new Date(year, month - 1, 1);
    const lastDay = new Date(year, month, 0);
    const daysInMonth = lastDay.getDate();
    const startDayOfWeek = firstDay.getDay(); // 0 = Sunday

    const days = [];

    // Add previous month's days
    const prevMonth = month === 1 ? 12 : month - 1;
    const prevYear = month === 1 ? year - 1 : year;
    const daysInPrevMonth = new Date(prevYear, prevMonth, 0).getDate();

    for (let i = startDayOfWeek - 1; i >= 0; i--) {
      days.push({
        day: daysInPrevMonth - i,
        isCurrentMonth: false,
        date: new Date(prevYear, prevMonth - 1, daysInPrevMonth - i)
      });
    }

    // Add current month's days
    for (let day = 1; day <= daysInMonth; day++) {
      const date = new Date(year, month - 1, day);
      const dayOfWeek = date.getDay();

      days.push({
        day,
        isCurrentMonth: true,
        date,
        isWeekend: dayOfWeek === 0 || dayOfWeek === 6,
        isHoliday: holidays.includes(day),
        isCleaning: cleaningDays.includes(day),
        isEvaporator: evaporatorDays.includes(day)
      });
    }

    // Add next month's days to fill the grid
    const remainingDays = 42 - days.length; // 6 weeks * 7 days
    const nextMonth = month === 12 ? 1 : month + 1;
    const nextYear = month === 12 ? year + 1 : year;

    for (let day = 1; day <= remainingDays; day++) {
      days.push({
        day,
        isCurrentMonth: false,
        date: new Date(nextYear, nextMonth - 1, day)
      });
    }

    return days;
  };

  const calendarDays = generateCalendarDays();
  const weekDays = ['일', '월', '화', '수', '목', '금', '토'];
  const monthNames = ['1월', '2월', '3월', '4월', '5월', '6월', '7월', '8월', '9월', '10월', '11월', '12월'];

  const toggleCleaning = (day) => {
    if (!day.isCurrentMonth) return;

    const newCleaningDays = cleaningDays.includes(day.day)
      ? cleaningDays.filter(d => d !== day.day)
      : [...cleaningDays, day.day];

    setCleaningDays(newCleaningDays);
  };

  const toggleEvaporator = (day) => {
    if (!day.isCurrentMonth) return;

    const newEvaporatorDays = evaporatorDays.includes(day.day)
      ? evaporatorDays.filter(d => d !== day.day)
      : [...evaporatorDays, day.day];

    setEvaporatorDays(newEvaporatorDays);
  };

  const handleFileUpload = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    if (!file.name.endsWith('.xlsx') && !file.name.endsWith('.xls')) {
      setUploadStatus('Excel 파일만 업로드 가능합니다.');
      return;
    }

    setUploadStatus('파일을 읽는 중...');

    try {
      const { default: XLSX } = await import('xlsx');

      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          const data = e.target.result;
          const workbook = XLSX.read(data, { type: 'array' });

          // Parse D/M inspection data
          const dmData = parseDMData(workbook);

          updateData({ dmData });
          setFileUploaded(true);
          setUploadStatus(`파일이 성공적으로 업로드되었습니다. (${Object.keys(dmData).length}개 편성 데이터)`);
        } catch (error) {
          console.error('Excel parsing error:', error);
          setUploadStatus('파일을 읽는 중 오류가 발생했습니다.');
        }
      };
      reader.readAsArrayBuffer(file);
    } catch (error) {
      console.error('File upload error:', error);
      setUploadStatus('파일 업로드 중 오류가 발생했습니다.');
    }
  };

  const parseDMData = (workbook) => {
    // This is a simplified parser - you may need to adjust based on actual Excel structure
    const worksheet = workbook.Sheets[workbook.SheetNames[0]];
    const dmData = {};

    // Parse data from rows 8-24 (편성1-17), columns 3-33 (1일-31일)
    for (let trainSet = 1; trainSet <= data.trainSets; trainSet++) {
      const row = 7 + trainSet; // Row 8 = index 7
      dmData[trainSet] = {};

      for (let day = 1; day <= 31; day++) {
        const col = 2 + day; // Column 3 = index 2
        const cellAddress = XLSX.utils.encode_cell({ r: row, c: col });
        const cell = worksheet[cellAddress];

        if (cell && cell.v) {
          const value = cell.v.toString().toUpperCase();
          // Check for daily inspection patterns: D, D/C, D/F, D/U, D/C/F
          if (/^D(\/[CFU])*$/.test(value)) {
            dmData[trainSet][day] = value;
          }
        }
      }
    }

    return dmData;
  };

  const handleNext = () => {
    updateData({
      cleaningDays,
      evaporatorDays
    });
    nextStep();
  };

  const getDayClassName = (day) => {
    let className = 'calendar-day';

    if (!day.isCurrentMonth) {
      className += ' other-month';
    }

    if (day.isCurrentMonth) {
      if (day.isHoliday) {
        className += ' holiday';
      }
      if (day.isCleaning) {
        className += ' cleaning';
      }
      if (day.isEvaporator) {
        className += ' evaporator';
      }
    }

    return className;
  };

  return (
    <div>
      <div className="form-section">
        <h2>📅 달력 설정</h2>
        <p style={{ color: '#b3b3b3', marginBottom: '1.5rem' }}>
          {year}년 {monthNames[month - 1]} 달력에서 하부청소 및 증발기 청소 날짜를 설정하세요.
        </p>

        {/* Calendar Legend */}
        <div style={{
          display: 'flex',
          gap: '1rem',
          marginBottom: '1.5rem',
          flexWrap: 'wrap',
          fontSize: '0.9rem'
        }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <div style={{
              width: '12px',
              height: '12px',
              backgroundColor: '#4CAF50',
              borderRadius: '2px'
            }}></div>
            <span>하부청소</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <div style={{
              width: '12px',
              height: '12px',
              backgroundColor: '#2196F3',
              borderRadius: '2px'
            }}></div>
            <span>증발기</span>
          </div>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <div style={{
              width: '12px',
              height: '12px',
              backgroundColor: '#ff4757',
              borderRadius: '2px'
            }}></div>
            <span>공휴일</span>
          </div>
        </div>

        {/* Calendar */}
        <div className="calendar">
          <div className="calendar-header">
            <h3 className="calendar-month">{year}년 {monthNames[month - 1]}</h3>
          </div>

          <div className="calendar-grid">
            {weekDays.map(day => (
              <div key={day} className="calendar-day-header">
                {day}
              </div>
            ))}
            {calendarDays.map((day, index) => (
              <div
                key={index}
                className={getDayClassName(day)}
                onClick={() => day.isCurrentMonth && toggleCleaning(day)}
                onDoubleClick={() => day.isCurrentMonth && toggleEvaporator(day)}
                title={
                  day.isCurrentMonth
                    ? `${day.day}일 - 클릭: 하부청소, 더블클릭: 증발기`
                    : ''
                }
              >
                <span className="calendar-day-number">{day.day}</span>
              </div>
            ))}
          </div>
        </div>

        <div style={{ marginTop: '1rem', fontSize: '0.9rem', color: '#b3b3b3' }}>
          💡 <strong>사용법:</strong> 클릭 = 하부청소 설정/해제, 더블클릭 = 증발기 청소 설정/해제
        </div>
      </div>

      {/* Excel File Upload */}
      <div className="form-section">
        <h2>📁 D/M 검수 파일 업로드</h2>
        <p style={{ color: '#b3b3b3', marginBottom: '1.5rem' }}>
          D/M 검수 일정이 포함된 Excel 파일을 업로드하세요. (선택사항)
        </p>

        <div
          className="file-upload"
          onClick={() => document.getElementById('excel-upload').click()}
        >
          <input
            id="excel-upload"
            type="file"
            accept=".xlsx,.xls"
            onChange={handleFileUpload}
            className="file-upload-input"
          />
          <div className="file-upload-content">
            <div className="file-upload-icon">📄</div>
            <div>
              <strong>Excel 파일을 선택하세요</strong>
              <p>또는 파일을 여기로 드래그하세요</p>
              <p style={{ fontSize: '0.8rem', color: '#888' }}>
                지원 형식: .xlsx, .xls
              </p>
            </div>
          </div>
        </div>

        {uploadStatus && (
          <div className={`alert ${fileUploaded ? 'alert-success' : 'alert-error'}`}>
            {uploadStatus}
          </div>
        )}

        <div className="alert alert-info">
          <span>📋</span>
          <div>
            <strong>Excel 파일 구조:</strong>
            <ul style={{ margin: '0.5rem 0 0 1rem' }}>
              <li>행 8-24: 편성1-17</li>
              <li>열 3-33: 1일-31일</li>
              <li>셀 값: D, D/C, D/F, D/U, D/C/F</li>
            </ul>
          </div>
        </div>
      </div>

      {/* Summary */}
      <div className="form-section">
        <h2>📊 설정 요약</h2>
        <div className="data-table">
          <table style={{ width: '100%' }}>
            <tbody>
              <tr>
                <td><strong>하부청소 날짜</strong></td>
                <td>
                  {cleaningDays.length > 0
                    ? cleaningDays.sort((a, b) => a - b).join(', ') + '일'
                    : '설정되지 않음'
                  }
                </td>
              </tr>
              <tr>
                <td><strong>증발기 청소 날짜</strong></td>
                <td>
                  {evaporatorDays.length > 0
                    ? evaporatorDays.sort((a, b) => a - b).join(', ') + '일'
                    : '설정되지 않음'
                  }
                </td>
              </tr>
              <tr>
                <td><strong>D/M 검수 데이터</strong></td>
                <td>
                  {fileUploaded ? '업로드됨' : '업로드되지 않음'}
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <div className="btn-group">
          <button className="btn btn-secondary" onClick={prevStep}>
            ← 이전 단계
          </button>
          <button
            className="btn btn-primary"
            onClick={handleNext}
            disabled={cleaningDays.length === 0 && evaporatorDays.length === 0}
          >
            자동 배정 실행 →
          </button>
        </div>
      </div>
    </div>
  );
};

export default CalendarSettings;