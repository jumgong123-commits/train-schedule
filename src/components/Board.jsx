import { useEffect, useRef, useState } from 'react';
import './Board.css';

const STORAGE_KEY = 'train-schedule-board';
const COLUMNS = [
  { id: 'todo', name: '할 일' },
  { id: 'doing', name: '진행 중' },
  { id: 'done', name: '완료' }
];

const loadCards = () => {
  try {
    const saved = JSON.parse(localStorage.getItem(STORAGE_KEY));
    if (!Array.isArray(saved)) return [];
    return saved.filter(
      (c) => c && c.id && typeof c.text === 'string' && COLUMNS.some((col) => col.id === c.status)
    );
  } catch {
    return [];
  }
};

// 카드를 지정한 칸의 index번째 위치로 옮긴 새 목록을 반환
const moveCard = (cards, id, status, index) => {
  const card = cards.find((c) => c.id === id);
  if (!card) return cards;
  const rest = cards.filter((c) => c.id !== id);
  const next = rest.filter((c) => c.status === status)[index];
  const at = next ? rest.indexOf(next) : rest.length;
  return [...rest.slice(0, at), { ...card, status }, ...rest.slice(at)];
};

// 포인터 위치에 해당하는 칸과 순서를 계산
const findTarget = (board, id, x, y) => {
  const column = [...board.querySelectorAll('[data-status]')].find((el) => {
    const r = el.getBoundingClientRect();
    return x >= r.left && x <= r.right && y >= r.top && y <= r.bottom;
  });
  if (!column) return null;
  const others = [...column.querySelectorAll('[data-card]')].filter((el) => el.dataset.card !== id);
  const index = others.filter((el) => {
    const r = el.getBoundingClientRect();
    return r.top + r.height / 2 < y;
  }).length;
  return { status: column.dataset.status, index };
};

const Board = () => {
  const [cards, setCards] = useState(loadCards);
  const [text, setText] = useState('');
  const [drag, setDrag] = useState(null);
  const [saveError, setSaveError] = useState(false);
  const [notice, setNotice] = useState('');
  const boardRef = useRef(null);
  const stopDragRef = useRef(null);
  const focusIdRef = useRef(null);

  const saveCards = (next) => {
    setCards(next);
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
      setSaveError(false);
    } catch {
      setSaveError(true);
    }
  };

  // 화면을 벗어날 때 끌기 동작 정리
  useEffect(() => () => stopDragRef.current?.(), []);

  // 키보드로 옮긴 카드에 초점 유지
  useEffect(() => {
    if (!focusIdRef.current) return;
    boardRef.current.querySelector(`[data-card="${focusIdRef.current}"] .board-handle`)?.focus();
    focusIdRef.current = null;
  }, [cards]);

  const addCard = (e) => {
    e.preventDefault();
    const value = text.trim();
    if (!value) return;
    const id = `${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
    saveCards([...cards, { id, text: value, status: 'todo' }]);
    setText('');
  };

  const deleteCard = (card) => {
    if (window.confirm(`'${card.text}' 항목을 삭제하시겠습니까?`)) {
      saveCards(cards.filter((c) => c.id !== card.id));
    }
  };

  const startDrag = (e, id) => {
    if (e.button !== 0 || !e.isPrimary || stopDragRef.current) return;
    if (e.target.closest('.board-delete')) return;
    // 터치는 손잡이로만 끌기 (카드 위에서 화면 스크롤 가능)
    if (e.pointerType === 'touch' && !e.target.closest('.board-handle')) return;

    const pointerId = e.pointerId;
    const startX = e.clientX;
    const startY = e.clientY + window.scrollY;
    let x = e.clientX;
    let y = e.clientY;
    let active = false;
    let target = null;
    let frame = 0;

    const update = () => {
      target = findTarget(boardRef.current, id, x, y);
      setDrag({ id, dx: x - startX, dy: y + window.scrollY - startY, target });
    };

    // 화면 위·아래 끝에서 자동 스크롤
    const autoScroll = () => {
      const step = y < 60 ? -10 : y > window.innerHeight - 60 ? 10 : 0;
      if (step) {
        const before = window.scrollY;
        window.scrollBy(0, step);
        if (window.scrollY !== before) update();
      }
      frame = requestAnimationFrame(autoScroll);
    };

    const onMove = (ev) => {
      if (ev.pointerId !== pointerId) return;
      x = ev.clientX;
      y = ev.clientY;
      if (!active) {
        if (Math.hypot(x - startX, y + window.scrollY - startY) < 5) return;
        active = true;
        frame = requestAnimationFrame(autoScroll);
      }
      update();
    };

    const stop = () => {
      cancelAnimationFrame(frame);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
      window.removeEventListener('pointercancel', onCancel);
      window.removeEventListener('keydown', onKey);
      stopDragRef.current = null;
      setDrag(null);
    };

    const onUp = (ev) => {
      if (ev.pointerId !== pointerId) return;
      if (active && target) saveCards(moveCard(cards, id, target.status, target.index));
      stop();
    };
    const onCancel = (ev) => {
      if (ev.pointerId === pointerId) stop();
    };
    const onKey = (ev) => {
      if (ev.key === 'Escape') stop();
    };

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
    window.addEventListener('pointercancel', onCancel);
    window.addEventListener('keydown', onKey);
    stopDragRef.current = stop;
  };

  const moveByKey = (e, card) => {
    const col = COLUMNS.findIndex((c) => c.id === card.status);
    const index = cards.filter((c) => c.status === card.status).indexOf(card);
    const moves = {
      ArrowUp: [col, index - 1],
      ArrowDown: [col, index + 1],
      ArrowLeft: [col - 1, index],
      ArrowRight: [col + 1, index]
    };
    if (!moves[e.key] || drag) return;
    e.preventDefault();
    const [toCol, wanted] = moves[e.key];
    const column = COLUMNS[toCol];
    if (!column || wanted < 0) return;
    const count = cards.filter((c) => c.status === column.id && c.id !== card.id).length;
    if (toCol === col && wanted > count) return;
    const toIndex = Math.min(wanted, count);
    focusIdRef.current = card.id;
    saveCards(moveCard(cards, card.id, column.id, toIndex));
    setNotice(`${card.text}: ${column.name} ${toIndex + 1}번째로 이동`);
  };

  return (
    <div className="form-section board-section">
      <h2>할 일 관리</h2>

      <form className="board-form" onSubmit={addCard}>
        <input
          className="form-input"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="할 일 입력"
          aria-label="할 일 입력"
          maxLength={200}
        />
        <button className="btn btn-primary" type="submit" disabled={!text.trim()}>
          추가
        </button>
      </form>

      {saveError && (
        <div className="alert alert-error" role="alert">
          브라우저에 저장하지 못하였습니다. 화면을 닫으면 변경 내용이 사라집니다.
        </div>
      )}

      <div className="board" ref={boardRef}>
        {COLUMNS.map((column) => {
          const list = cards.filter((c) => c.status === column.id);
          const target = drag?.target?.status === column.id ? drag.target : null;
          const others = list.filter((c) => c.id !== drag?.id);
          const lineBefore = target && others[target.index]?.id;
          return (
            <section
              key={column.id}
              className={`board-column ${target ? 'over' : ''}`}
              data-status={column.id}
              aria-label={column.name}
            >
              <h3>
                {column.name} <span className="board-count">{list.length}건</span>
              </h3>
              <ul>
                {list.map((card) => {
                  const dragging = drag?.id === card.id;
                  return [
                    lineBefore === card.id && <li key="line" className="board-line" aria-hidden="true" />,
                    <li
                      key={card.id}
                      data-card={card.id}
                      className={`board-card ${dragging ? 'dragging' : ''}`}
                      style={dragging ? { transform: `translate(${drag.dx}px, ${drag.dy}px)` } : undefined}
                      onPointerDown={(e) => startDrag(e, card.id)}
                    >
                      <button
                        type="button"
                        className="board-handle"
                        aria-label={`${card.text} 이동 (방향키 사용)`}
                        onKeyDown={(e) => moveByKey(e, card)}
                      >
                        ⠿
                      </button>
                      <span className="board-text">{card.text}</span>
                      <button
                        type="button"
                        className="board-delete"
                        aria-label={`${card.text} 삭제`}
                        onClick={() => deleteCard(card)}
                      >
                        ×
                      </button>
                    </li>
                  ];
                })}
                {target && !lineBefore && <li className="board-line" aria-hidden="true" />}
              </ul>
              {list.length === 0 && !target && <p className="board-empty">등록된 항목 없음</p>}
            </section>
          );
        })}
      </div>

      <p className="board-help">
        카드를 끌어 다른 칸으로 옮기거나 순서를 변경합니다. 휴대전화에서는 카드 왼쪽 손잡이(⠿)를 끌어 이동합니다.
        내용은 현재 사용 중인 브라우저에만 저장됩니다.
      </p>
      <div className="board-notice" aria-live="polite">{notice}</div>
    </div>
  );
};

export default Board;
