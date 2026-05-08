import React, { useState, useEffect } from 'react';

const AssignmentResults = ({ data, updateData, nextStep, prevStep }) => {
  const [assignmentResults, setAssignmentResults] = useState(data.assignmentResults);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const { year, month, trainSets, holidays, cleaningDays, evaporatorDays, dmData } = data;

  useEffect(() => {
    if (!assignmentResults) {
      performAutoAssignment();
    }
  }, []);

  const getDaysInMonth = (year, month) => {
    return new Date(year, month, 0).getDate();
  };

  const getWeekday = (year, month, day) => {
    return new Date(year, month - 1, day).getDay(); // 0 = Sunday, 1 = Monday, ...
  };

  const isWeekday = (year, month, day) => {
    const weekday = getWeekday(year, month, day);
    return weekday >= 1 && weekday <= 5; // Monday to Friday
  };

  const isAvailableDay = (year, month, day, trainSet, dmData) => {
    // Check if day exists in month
    const daysInMonth = getDaysInMonth(year, month);
    if (day < 1 || day > daysInMonth) return false;

    // Check if it's a holiday
    if (holidays.includes(day)) return false;

    // Check if it's a cleaning day (하부청소)
    if (cleaningDays.includes(day)) return false;

    // Check if train set has daily inspection (D) on this day
    if (dmData && dmData[trainSet] && dmData[trainSet][day]) {
      const inspection = dmData[trainSet][day];
      return inspection.includes('D'); // Must have daily inspection
    }

    return true;
  };

  const canAssignCoolingFilter = (year, month, day, trainSet, dmData, evaporatorDays, assignedDays = []) => {
    // Basic availability check
    if (!isAvailableDay(year, month, day, trainSet, dmData)) return false;

    // Cannot assign on evaporator days
    if (evaporatorDays.includes(day)) return false;

    // On evaporator days, maximum 2 train sets can be assigned cooling filter
    if (evaporatorDays.includes(day)) {
      const existingAssignments = assignedDays.filter(d => d.day === day && d.type === 'cooling').length;
      if (existingAssignments >= 2) return false;
    }

    // Weekday: prefer 1-2 train sets, Saturday: up to 4 train sets
    const weekday = getWeekday(year, month, day);
    if (weekday === 6) { // Saturday
      const existingAssignments = assignedDays.filter(d => d.day === day && d.type === 'cooling').length;
      return existingAssignments < 4;
    } else if (isWeekday(year, month, day)) {
      const existingAssignments = assignedDays.filter(d => d.day === day && d.type === 'cooling').length;
      return existingAssignments < 2;
    }

    return false; // Sunday not preferred
  };

  const performAutoAssignment = () => {
    setLoading(true);
    setError('');

    try {
      const daysInMonth = getDaysInMonth(year, month);
      const assignments = {
        general: {}, // 대청소
        cooling: {}, // 냉방필터
        summary: {
          generalAssigned: 0,
          coolingAssigned: 0,
          totalGeneral: trainSets,
          totalCooling: trainSets * 2
        }
      };

      // Initialize assignment arrays
      for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
        assignments.general[trainSet] = [];
        assignments.cooling[trainSet] = [];
      }

      // Assign 대청소 (general cleaning) - once per train set, prefer weekdays
      const assignGeneral = () => {
        for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
          let assigned = false;

          // First pass: try weekdays
          for (let day = 1; day <= daysInMonth && !assigned; day++) {
            if (isWeekday(year, month, day) && isAvailableDay(year, month, day, trainSet, dmData)) {
              assignments.general[trainSet].push(day);
              assignments.summary.generalAssigned++;
              assigned = true;
            }
          }

          // Second pass: try any available day if weekday assignment failed
          if (!assigned) {
            for (let day = 1; day <= daysInMonth && !assigned; day++) {
              if (isAvailableDay(year, month, day, trainSet, dmData)) {
                assignments.general[trainSet].push(day);
                assignments.summary.generalAssigned++;
                assigned = true;
              }
            }
          }
        }
      };

      // Assign 냉방필터 (cooling filter) - twice per train set with constraints
      const assignCooling = () => {
        // Create array of all train sets with their constraints
        const trainSetsToAssign = [];
        for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
          // Calculate available days for this train set
          const availableDays = [];
          for (let day = 1; day <= daysInMonth; day++) {
            if (canAssignCoolingFilter(year, month, day, trainSet, dmData, evaporatorDays, [])) {
              availableDays.push(day);
            }
          }

          trainSetsToAssign.push({
            trainSet,
            availableDays,
            assignedCount: 0,
            lastAssignedDay: 0
          });
        }

        // Sort by availability (least available first)
        trainSetsToAssign.sort((a, b) => a.availableDays.length - b.availableDays.length);

        // Track all assignments for daily limits
        const dailyAssignments = {};

        // Assign cooling filter twice per train set
        for (const trainInfo of trainSetsToAssign) {
          const { trainSet, availableDays } = trainInfo;

          for (let attempt = 0; attempt < 2; attempt++) {
            let assigned = false;

            // Try to find a suitable day
            for (const day of availableDays) {
              // Check minimum gap of 5 days
              if (trainInfo.lastAssignedDay > 0 && Math.abs(day - trainInfo.lastAssignedDay) < 5) {
                continue;
              }

              // Check daily limits
              if (!dailyAssignments[day]) {
                dailyAssignments[day] = 0;
              }

              const weekday = getWeekday(year, month, day);
              let maxDailyAssignments = 2; // Default for weekdays

              if (weekday === 6) { // Saturday
                maxDailyAssignments = 4;
              } else if (evaporatorDays.includes(day)) {
                maxDailyAssignments = 2;
              }

              if (dailyAssignments[day] < maxDailyAssignments) {
                assignments.cooling[trainSet].push(day);
                assignments.summary.coolingAssigned++;
                trainInfo.assignedCount++;
                trainInfo.lastAssignedDay = day;
                dailyAssignments[day]++;
                assigned = true;
                break;
              }
            }

            if (!assigned) {
              console.warn(`Could not assign cooling filter #${attempt + 1} to train set ${trainSet}`);
            }
          }
        }
      };

      assignGeneral();
      assignCooling();

      setAssignmentResults(assignments);
      updateData({ assignmentResults: assignments });

    } catch (err) {
      console.error('Assignment error:', err);
      setError('자동 배정 중 오류가 발생했습니다: ' + err.message);
    } finally {
      setLoading(false);
    }
  };

  const generateCalendarView = () => {
    if (!assignmentResults) return null;

    const daysInMonth = getDaysInMonth(year, month);
    const firstDay = new Date(year, month - 1, 1);
    const startDayOfWeek = firstDay.getDay();

    const calendarData = [];

    // Generate calendar data with assignments
    for (let day = 1; day <= daysInMonth; day++) {
      const dayData = {
        day,
        isHoliday: holidays.includes(day),
        isCleaning: cleaningDays.includes(day),
        isEvaporator: evaporatorDays.includes(day),
        weekday: getWeekday(year, month, day),
        assignments: {
          general: [],
          cooling: []
        }
      };

      // Find assignments for this day
      for (let trainSet = 1; trainSet <= trainSets; trainSet++) {
        if (assignmentResults.general[trainSet].includes(day)) {
          dayData.assignments.general.push(trainSet);
        }
        if (assignmentResults.cooling[trainSet].includes(day)) {
          dayData.assignments.cooling.push(trainSet);
        }
      }

      calendarData.push(dayData);
    }

    return calendarData;
  };

  const calendarData = generateCalendarView();

  if (loading) {
    return (
      <div className="loading">
        <div className="spinner"></div>
        <p>자동 배정을 수행하는 중...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div>
        <div className="alert alert-error">
          <span>❌</span>
          {error}
        </div>
        <div className="btn-group">
          <button className="btn btn-secondary" onClick={prevStep}>
            ← 이전 단계
          </button>
          <button className="btn btn-outline" onClick={performAutoAssignment}>
            다시 시도
          </button>
        </div>
      </div>
    );
  }

  return (
    <div>
      {/* Summary */}
      <div className="form-section">
        <h2>📊 자동 배정 결과</h2>

        {assignmentResults && (
          <>
            <div className="form-row" style={{ marginBottom: '1.5rem' }}>
              <div className="alert alert-success">
                <span>✅</span>
                <div>
                  <strong>대청소 배정:</strong> {assignmentResults.summary.generalAssigned}/{assignmentResults.summary.totalGeneral} 편성
                </div>
              </div>
              <div className="alert alert-info">
                <span>❄️</span>
                <div>
                  <strong>냉방필터 배정:</strong> {assignmentResults.summary.coolingAssigned}/{assignmentResults.summary.totalCooling} 회
                </div>
              </div>
            </div>

            {/* Calendar View */}
            <div style={{ marginBottom: '2rem' }}>
              <h3 style={{ color: '#FF6B35', marginBottom: '1rem' }}>📅 월간 배정 현황</h3>
              <div className="calendar">
                <div className="calendar-grid">
                  <div className="calendar-day-header">일</div>
                  <div className="calendar-day-header">월</div>
                  <div className="calendar-day-header">화</div>
                  <div className="calendar-day-header">수</div>
                  <div className="calendar-day-header">목</div>
                  <div className="calendar-day-header">금</div>
                  <div className="calendar-day-header">토</div>

                  {/* Empty cells for days before month start */}
                  {Array(new Date(year, month - 1, 1).getDay()).fill(null).map((_, index) => (
                    <div key={`empty-${index}`} className="calendar-day other-month"></div>
                  ))}

                  {/* Calendar days */}
                  {calendarData && calendarData.map((dayData) => {
                    let className = 'calendar-day';
                    if (dayData.isHoliday) className += ' holiday';
                    if (dayData.isCleaning) className += ' cleaning';
                    if (dayData.isEvaporator) className += ' evaporator';

                    return (
                      <div key={dayData.day} className={className}>
                        <div className="calendar-day-number">{dayData.day}</div>
                        <div style={{ fontSize: '0.7rem', marginTop: '2px' }}>
                          {dayData.assignments.general.length > 0 && (
                            <div style={{ color: '#4CAF50' }}>
                              대청소: {dayData.assignments.general.join(',')}편성
                            </div>
                          )}
                          {dayData.assignments.cooling.length > 0 && (
                            <div style={{ color: '#2196F3' }}>
                              냉방: {dayData.assignments.cooling.join(',')}편성
                            </div>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>

            {/* Detailed Table */}
            <div style={{ marginBottom: '2rem' }}>
              <h3 style={{ color: '#FF6B35', marginBottom: '1rem' }}>📋 편성별 배정 상세</h3>
              <div className="data-table" style={{ overflowX: 'auto' }}>
                <table style={{ width: '100%', minWidth: '800px' }}>
                  <thead>
                    <tr>
                      <th>편성</th>
                      <th>대청소</th>
                      <th>냉방필터 1차</th>
                      <th>냉방필터 2차</th>
                      <th>총 배정</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Array.from({ length: trainSets }, (_, i) => {
                      const trainSet = i + 1;
                      const generalDays = assignmentResults.general[trainSet] || [];
                      const coolingDays = assignmentResults.cooling[trainSet] || [];

                      return (
                        <tr key={trainSet}>
                          <td><strong>{trainSet}편성</strong></td>
                          <td>
                            {generalDays.length > 0 ? `${generalDays[0]}일` : '-'}
                          </td>
                          <td>
                            {coolingDays.length > 0 ? `${coolingDays[0]}일` : '-'}
                          </td>
                          <td>
                            {coolingDays.length > 1 ? `${coolingDays[1]}일` : '-'}
                          </td>
                          <td>
                            {generalDays.length + coolingDays.length}회
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Legend */}
            <div style={{ marginBottom: '2rem' }}>
              <h4 style={{ color: '#FF6B35', marginBottom: '0.5rem' }}>범례</h4>
              <div style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', fontSize: '0.9rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '12px', height: '12px', backgroundColor: '#4CAF50', borderRadius: '2px' }}></div>
                  <span>대청소</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '12px', height: '12px', backgroundColor: '#2196F3', borderRadius: '2px' }}></div>
                  <span>냉방필터</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '12px', height: '12px', backgroundColor: '#ff4757', borderRadius: '2px' }}></div>
                  <span>공휴일</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '12px', height: '12px', backgroundColor: '#9C27B0', borderRadius: '2px' }}></div>
                  <span>하부청소</span>
                </div>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                  <div style={{ width: '12px', height: '12px', backgroundColor: '#FF9800', borderRadius: '2px' }}></div>
                  <span>증발기</span>
                </div>
              </div>
            </div>
          </>
        )}

        <div className="btn-group">
          <button className="btn btn-secondary" onClick={prevStep}>
            ← 이전 단계
          </button>
          <button className="btn btn-outline" onClick={performAutoAssignment}>
            다시 배정
          </button>
          <button
            className="btn btn-primary"
            onClick={nextStep}
            disabled={!assignmentResults}
          >
            Excel 파일 생성 →
          </button>
        </div>
      </div>
    </div>
  );
};

export default AssignmentResults;