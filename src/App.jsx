import React, { useState } from 'react';
import './App.css';
import BasicSettings from './components/BasicSettings';
import CalendarSettings from './components/CalendarSettings';
import AssignmentResults from './components/AssignmentResults';
import FileSave from './components/FileSave';
import Board from './components/Board';

function App() {
  const [currentStep, setCurrentStep] = useState(0);
  const [showBoard, setShowBoard] = useState(false);
  const [data, setData] = useState({
    year: new Date().getFullYear(),
    month: new Date().getMonth() + 1,
    holidays: [],
    trainSets: 17,
    cleaningDays: [],
    evaporatorDays: [],
    dmData: null,
    assignmentResults: null
  });

  const steps = [
    { id: 0, name: '기본설정', component: BasicSettings },
    { id: 1, name: '달력설정', component: CalendarSettings },
    { id: 2, name: '배정결과', component: AssignmentResults },
    { id: 3, name: '파일저장', component: FileSave }
  ];

  const nextStep = () => {
    if (currentStep < steps.length - 1) {
      setCurrentStep(currentStep + 1);
    }
  };

  const prevStep = () => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1);
    }
  };

  const goToStep = (step) => {
    setShowBoard(false);
    setCurrentStep(step);
  };

  const updateData = (newData) => {
    setData(prevData => ({ ...prevData, ...newData }));
  };

  const CurrentComponent = steps[currentStep].component;

  return (
    <div className="app">
      <header className="app-header">
        <h1>전동차 청소계획 자동화 시스템</h1>
        <p>효율적인 전동차 청소 및 점검 일정 관리</p>
      </header>

      <nav className="tab-navigation">
        {steps.map((step) => (
          <button
            key={step.id}
            className={`tab-button ${!showBoard && currentStep === step.id ? 'active' : ''} ${currentStep > step.id ? 'completed' : ''}`}
            onClick={() => goToStep(step.id)}
            disabled={currentStep < step.id}
          >
            <span className="step-number">{step.id + 1}</span>
            <span className="step-name">{step.name}</span>
          </button>
        ))}
        <button
          className={`tab-button ${showBoard ? 'active' : ''}`}
          onClick={() => setShowBoard(true)}
        >
          <span className="step-name">할 일</span>
        </button>
      </nav>

      <main className="main-content">
        {showBoard && (
          <div className="step-content">
            <Board />
          </div>
        )}
        {/* 할 일 화면을 여는 동안에도 입력 중인 내용을 유지하기 위해 숨김 처리 */}
        <div className="step-content" hidden={showBoard}>
          <CurrentComponent
            data={data}
            updateData={updateData}
            nextStep={nextStep}
            prevStep={prevStep}
            currentStep={currentStep}
          />
        </div>
      </main>

      <footer className="app-footer">
        <p>© 2026 전동차 청소계획 자동화 시스템</p>
      </footer>
    </div>
  );
}

export default App;