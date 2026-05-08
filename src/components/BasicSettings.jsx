import React, { useState } from 'react';

const BasicSettings = ({ data, updateData, nextStep }) => {
  const [formData, setFormData] = useState({
    year: data.year,
    month: data.month,
    trainSets: data.trainSets,
    holidays: data.holidays.join(', ')
  });

  const [errors, setErrors] = useState({});

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));

    // Clear error when user starts typing
    if (errors[name]) {
      setErrors(prev => ({ ...prev, [name]: '' }));
    }
  };

  const validateForm = () => {
    const newErrors = {};

    if (!formData.year || formData.year < 2020 || formData.year > 2030) {
      newErrors.year = '올바른 연도를 입력하세요 (2020-2030)';
    }

    if (!formData.month || formData.month < 1 || formData.month > 12) {
      newErrors.month = '올바른 월을 입력하세요 (1-12)';
    }

    if (!formData.trainSets || formData.trainSets < 1 || formData.trainSets > 50) {
      newErrors.trainSets = '올바른 편성수를 입력하세요 (1-50)';
    }

    // Validate holidays format
    if (formData.holidays.trim()) {
      const holidayList = formData.holidays.split(',').map(h => h.trim()).filter(h => h);
      const invalidHolidays = holidayList.filter(h => {
        const day = parseInt(h);
        return isNaN(day) || day < 1 || day > 31;
      });

      if (invalidHolidays.length > 0) {
        newErrors.holidays = '공휴일은 1-31 사이의 숫자로 입력하세요 (예: 1, 15, 25)';
      }
    }

    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = () => {
    if (validateForm()) {
      const holidayList = formData.holidays.trim()
        ? formData.holidays.split(',').map(h => parseInt(h.trim())).filter(h => !isNaN(h))
        : [];

      updateData({
        year: parseInt(formData.year),
        month: parseInt(formData.month),
        trainSets: parseInt(formData.trainSets),
        holidays: holidayList
      });

      nextStep();
    }
  };

  const getDaysInMonth = (year, month) => {
    return new Date(year, month, 0).getDate();
  };

  const maxDays = getDaysInMonth(formData.year, formData.month);

  return (
    <div>
      <div className="form-section">
        <h2>📅 기본 설정</h2>
        <p style={{ color: '#b3b3b3', marginBottom: '1.5rem' }}>
          청소계획을 수립할 연도, 월, 편성수와 공휴일을 설정하세요.
        </p>

        <div className="form-row">
          <div className="form-group">
            <label htmlFor="year">연도</label>
            <input
              type="number"
              id="year"
              name="year"
              className={`form-input ${errors.year ? 'error' : ''}`}
              value={formData.year}
              onChange={handleChange}
              min="2020"
              max="2030"
              placeholder="예: 2024"
            />
            {errors.year && <div className="alert alert-error" style={{ marginTop: '0.5rem', padding: '0.5rem' }}>
              {errors.year}
            </div>}
          </div>

          <div className="form-group">
            <label htmlFor="month">월</label>
            <select
              id="month"
              name="month"
              className={`form-input ${errors.month ? 'error' : ''}`}
              value={formData.month}
              onChange={handleChange}
            >
              {[...Array(12)].map((_, i) => (
                <option key={i + 1} value={i + 1}>
                  {i + 1}월
                </option>
              ))}
            </select>
            {errors.month && <div className="alert alert-error" style={{ marginTop: '0.5rem', padding: '0.5rem' }}>
              {errors.month}
            </div>}
          </div>

          <div className="form-group">
            <label htmlFor="trainSets">편성수</label>
            <input
              type="number"
              id="trainSets"
              name="trainSets"
              className={`form-input ${errors.trainSets ? 'error' : ''}`}
              value={formData.trainSets}
              onChange={handleChange}
              min="1"
              max="50"
              placeholder="예: 17"
            />
            {errors.trainSets && <div className="alert alert-error" style={{ marginTop: '0.5rem', padding: '0.5rem' }}>
              {errors.trainSets}
            </div>}
          </div>
        </div>

        <div className="form-group">
          <label htmlFor="holidays">
            공휴일 (선택사항)
            <span style={{ color: '#888', fontSize: '0.9rem', fontWeight: 'normal' }}>
              - 쉼표로 구분하여 날짜 입력 (예: 1, 15, 25)
            </span>
          </label>
          <input
            type="text"
            id="holidays"
            name="holidays"
            className={`form-input ${errors.holidays ? 'error' : ''}`}
            value={formData.holidays}
            onChange={handleChange}
            placeholder="예: 1, 15, 25"
          />
          {errors.holidays && <div className="alert alert-error" style={{ marginTop: '0.5rem', padding: '0.5rem' }}>
            {errors.holidays}
          </div>}
          <div style={{ color: '#888', fontSize: '0.85rem', marginTop: '0.5rem' }}>
            {formData.year && formData.month && `${formData.year}년 ${formData.month}월은 총 ${maxDays}일까지 있습니다.`}
          </div>
        </div>

        <div className="alert alert-info">
          <span>📋</span>
          <div>
            <strong>설정 정보:</strong>
            <ul style={{ margin: '0.5rem 0 0 1rem' }}>
              <li>편성수: 각 편성별로 청소 일정이 배정됩니다</li>
              <li>공휴일: 청소 배정에서 제외됩니다</li>
              <li>대청소: 전편성이 월 1회씩 배정됩니다</li>
              <li>냉방필터: 전편성이 월 2회씩 배정됩니다</li>
            </ul>
          </div>
        </div>

        <div className="btn-group">
          <button
            className="btn btn-primary"
            onClick={handleSubmit}
          >
            다음 단계 →
          </button>
        </div>
      </div>
    </div>
  );
};

export default BasicSettings;