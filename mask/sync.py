# -*- coding: utf-8 -*-
"""
클로드용 자료 변환 프로그램

- 원본 폴더(기본: D:\\)의 한글, 워드, 엑셀, 파워포인트, PDF 파일을 찾아
  이름·전화번호 등을 ○○ 으로 가린 후 .md 파일로 변환한다.
- 변환 파일은 결과 폴더(기본: D:\\클로드)에 원본과 같은 폴더 구조로 저장한다.
- 다시 실행하면 새로 생기거나 바뀐 파일만 변환하고, 지워진 파일은 결과에서도 지운다.
- 인터넷을 사용하지 않는다. (내 PC 안에서만 처리)
"""

import datetime
import hashlib
import json
import os
import queue
import re
import sys
import threading
import time

import mask  # 같은 폴더의 가림 기능

변환버전 = 5
기준폴더 = os.path.dirname(os.path.abspath(__file__))
설정파일 = os.path.join(기준폴더, "설정.json")
상태파일 = os.path.join(기준폴더, "상태.json")
제외목록파일 = os.path.join(기준폴더, "제외폴더.txt")
가림목록파일 = os.path.join(기준폴더, "가림목록.txt")
기록파일 = os.path.join(기준폴더, "처리기록.txt")

대상확장자 = {".hwp", ".hwpx", ".doc", ".docx", ".xls", ".xlsx", ".xlsm",
          ".ppt", ".pptx", ".pdf"}
제외폴더이름 = {"$RECYCLE.BIN", "System Volume Information", "Recovery", "Config.Msi",
          "Windows", "Program Files", "Program Files (x86)", "ProgramData",
          "AppData", "node_modules", "__pycache__"}
최대크기MB = 200
경로한도 = 200  # 이 길이를 넘으면 파일명을 줄임 (오피스·탐색기 경로 제한 대비)
윈도우 = os.name == "nt"


# ───────── 공통 ─────────
def 긴경로(경로):
    """윈도우에서 260자를 넘는 경로도 다룰 수 있도록 \\\\?\\ 를 붙인다."""
    경로 = os.path.abspath(경로)
    if 윈도우 and not 경로.startswith("\\\\?\\"):
        return "\\\\?\\" + 경로
    return 경로


def 보통경로(경로):
    return 경로[4:] if 경로.startswith("\\\\?\\") else 경로


def 같은위치(경로):
    return os.path.normcase(os.path.abspath(보통경로(경로))).rstrip("\\/")


def json읽기(경로, 기본값):
    try:
        with open(경로, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return 기본값


def json저장(경로, 값):
    임시 = 경로 + ".tmp"
    with open(임시, "w", encoding="utf-8") as f:
        json.dump(값, f, ensure_ascii=False)
    os.replace(임시, 경로)


def 기본설정():
    드라이브 = os.path.splitdrive(기준폴더)[0] or "D:"
    if not 윈도우:
        드라이브 = os.path.expanduser("~")
    return {"원본": 드라이브 + os.sep, "결과": os.path.join(드라이브 + os.sep, "클로드"),
            "기준일": "2023-01-01", "기준": "수정한 날짜", "직위가림": "이름 옆만"}


def 기준시각(글):
    """'2023-01-01' 형식의 날짜를 시각 값으로 바꾼다. 빈칸이면 None (전체 변환)"""
    글 = 글.strip().replace(".", "-").replace("/", "-")
    if not 글:
        return None
    return datetime.datetime.strptime(글, "%Y-%m-%d").timestamp()


def 만든시각(정보):
    if hasattr(정보, "st_birthtime"):
        return 정보.st_birthtime
    return 정보.st_ctime if 윈도우 else 정보.st_mtime


def 설정읽기():
    설정 = 기본설정()
    설정.update(json읽기(설정파일, {}))
    return 설정


def 제외목록읽기():
    if not os.path.exists(제외목록파일):
        with open(제외목록파일, "w", encoding="utf-8") as f:
            f.write("# 변환하지 않을 폴더를 한 줄에 하나씩 적으십시오. (#으로 시작하는 줄은 무시됨)\n")
            f.write("# 예시)\n# D:\\개인자료\n# D:\\인사기록\n")
    목록 = []
    for 줄 in mask.글읽기(제외목록파일).splitlines():
        줄 = 줄.strip()
        if 줄 and not 줄.startswith("#"):
            목록.append(같은위치(줄))
    return 목록


def 숨김폴더(항목):
    if not 윈도우:
        return 항목.name.startswith(".")
    try:
        속성 = 항목.stat(follow_symlinks=False).st_file_attributes
    except Exception:
        return True
    # 숨김(2), 시스템(4), 바로가기 폴더(0x400)는 건너뜀
    return bool(속성 & (0x2 | 0x4 | 0x400))


def 파일찾기(원본, 제외경로들, 중지):
    """원본 폴더 아래의 변환 대상 파일을 찾는다. (상대경로, 전체경로, 수정시각, 크기)"""
    뿌리 = 긴경로(원본)
    if not 뿌리.endswith(os.sep):
        뿌리 += os.sep
    쌓기 = [뿌리]
    while 쌓기:
        if 중지.is_set():
            return
        폴더 = 쌓기.pop()
        try:
            항목들 = list(os.scandir(폴더))
        except Exception:
            continue
        for 항목 in 항목들:
            try:
                if 항목.is_dir(follow_symlinks=False):
                    이름 = 항목.name
                    if 이름.startswith(("$", ".", "~")) or 이름 in 제외폴더이름:
                        continue
                    if 숨김폴더(항목):
                        continue
                    위치 = 같은위치(항목.path)
                    if any(위치 == x or 위치.startswith(x + os.sep) for x in 제외경로들):
                        continue
                    쌓기.append(항목.path)
                elif 항목.is_file(follow_symlinks=False):
                    이름 = 항목.name
                    if 이름.startswith("~$"):
                        continue
                    if os.path.splitext(이름)[1].lower() not in 대상확장자:
                        continue
                    정보 = 항목.stat()
                    상대 = 항목.path[len(뿌리):]
                    yield 상대, 항목.path, 정보.st_mtime, 정보.st_size, 만든시각(정보)
            except Exception:
                continue


def 짧은해시(글):
    return hashlib.md5(글.encode("utf-8")).hexdigest()[:4]


def 경로가림(상대, 명단, 이름들, 규칙):
    """폴더·파일 이름에 들어 있는 이름·전화번호를 가린다."""
    조각들 = re.split(r"[\\/]", 상대)
    새조각 = []
    for 조각 in 조각들:
        가린것 = mask.가리기(조각, 명단, 이름들, 규칙, {})
        if 가린것 != 조각:  # 가린 경우 같은 이름이 생기지 않도록 구분기호 추가
            몸, 확장 = os.path.splitext(가린것)
            가린것 = f"{몸}_{짧은해시(조각)}{확장}"
        가린것 = re.sub(r'[<>:"|?*]', "_", 가린것)
        새조각.append(가린것)
    return os.sep.join(새조각)


def 결과상대경로(상대, 결과폴더, 명단, 이름들, 규칙):
    가린 = 경로가림(상대, 명단, 이름들, 규칙) + ".md"
    전체길이 = len(보통경로(os.path.abspath(결과폴더))) + 1 + len(가린)
    if 전체길이 > 경로한도:
        폴더, 파일명 = os.path.split(가린)
        원래확장 = os.path.splitext(os.path.splitext(파일명)[0])[1]  # 예: .hwp
        남는길이 = max(8, len(파일명) - (전체길이 - 경로한도))
        몸 = 파일명[:max(1, 남는길이 - len(원래확장) - 8)]
        가린 = os.path.join(폴더, f"{몸}_{짧은해시(상대)}{원래확장}.md")
    return 가린


def 빈폴더정리(경로, 결과폴더):
    뿌리 = 같은위치(결과폴더)
    폴더 = os.path.dirname(경로)
    while 같은위치(폴더) != 뿌리 and 같은위치(폴더).startswith(뿌리):
        try:
            os.rmdir(폴더)
        except OSError:
            break
        폴더 = os.path.dirname(폴더)


def 이름양식(이름들):
    return mask.이름정규식(이름들)


# ───────── 변환 작업 ─────────
class 변환기:
    def __init__(self, 원본, 결과, 알림, 기준일="", 기준="수정한 날짜", 직위가림="이름 옆만"):
        self.직위가림 = 직위가림
        self.기준일 = 기준일
        self.기준시각 = 기준시각(기준일)
        self.기준 = 기준
        self.원본 = 원본
        self.결과 = 결과
        self.알림 = 알림  # 알림(종류, 내용)
        self.중지 = threading.Event()
        self.기록 = []

    def 로그(self, 글):
        self.기록.append(f"{datetime.datetime.now():%H:%M:%S} {글}")
        self.알림("로그", 글)

    def 실행(self):
        시작시각 = time.time()
        os.makedirs(긴경로(self.결과), exist_ok=True)

        명단 = mask.명단읽기()
        규칙 = mask.규칙만들기()
        명단해시 = hashlib.md5(mask.글읽기(mask.명단파일).encode("utf-8")).hexdigest() \
            if os.path.exists(mask.명단파일) else ""

        상태 = json읽기(상태파일, {})
        전체새로 = (상태.get("버전") != 변환버전 or 상태.get("명단해시") != 명단해시
                or 상태.get("직위가림", "이름 옆만") != self.직위가림
                or 같은위치(상태.get("원본", "")) != 같은위치(self.원본)
                or 같은위치(상태.get("결과", "")) != 같은위치(self.결과))
        파일상태 = 상태.get("파일", {})
        이름들 = {n for n in 상태.get("이름", []) if n not in mask.이름제외}

        if 전체새로 and 파일상태:
            self.로그("설정 또는 명단.txt 가 바뀌어 전체를 다시 변환합니다.")
            for 정보 in 파일상태.values():
                if 정보.get("o"):
                    대상 = 긴경로(os.path.join(상태.get("결과", self.결과), 정보["o"]))
                    try:
                        os.remove(대상)
                        빈폴더정리(대상, 상태.get("결과", self.결과))
                    except OSError:
                        pass
            파일상태 = {}

        def 상태저장():
            json저장(상태파일, {"버전": 변환버전, "명단해시": 명단해시, "직위가림": self.직위가림, "원본": self.원본,
                           "결과": self.결과, "이름": sorted(이름들), "파일": 파일상태})

        # 1. 파일 목록
        self.알림("단계", "파일 목록을 만드는 중...")
        제외경로 = 제외목록읽기() + [같은위치(self.결과), 같은위치(기준폴더)]
        목록 = {}
        기간외 = 0
        for 상대, 전체, 수정, 크기, 만든 in 파일찾기(self.원본, 제외경로, self.중지):
            if self.기준시각 is not None:
                날짜 = 만든 if self.기준 == "만든 날짜" else 수정
                if 날짜 < self.기준시각:
                    기간외 += 1  # 기준일 이전 파일은 변환하지 않음 (이미 변환된 것은 결과에서 삭제)
                    continue
            목록[상대] = (전체, 수정, 크기)
            if len(목록) % 500 == 0:
                self.알림("단계", f"파일 목록을 만드는 중... {len(목록)}개")
        if self.기준시각 is not None:
            self.로그(f"{self.기준} 기준 {self.기준일} 이후 파일만 변환합니다. (이전 파일 {기간외}개 제외)")
        if self.중지.is_set():
            self.로그("중지되었습니다.")
            return

        # 2. 지워진 파일 정리
        삭제수 = 0
        for 상대 in [k for k in 파일상태 if k not in 목록]:
            정보 = 파일상태.pop(상대)
            if 정보.get("o"):
                대상 = 긴경로(os.path.join(self.결과, 정보["o"]))
                try:
                    os.remove(대상)
                    빈폴더정리(대상, self.결과)
                except OSError:
                    pass
            삭제수 += 1

        # 3. 새 파일·바뀐 파일 변환
        할일 = [k for k, (_, 수정, 크기) in 목록.items()
              if k not in 파일상태 or 파일상태[k]["m"] != 수정 or 파일상태[k]["s"] != 크기]
        할일.sort()
        이전이름 = set(이름들)
        신규수 = 변경수 = 오류수 = 0
        self.로그(f"전체 {len(목록)}개 중 변환 대상 {len(할일)}개, 삭제 {삭제수}개")

        for 순번, 상대 in enumerate(할일, 1):
            if self.중지.is_set():
                self.로그("중지되었습니다. 다음 실행 때 이어서 변환합니다.")
                break
            전체, 수정, 크기 = 목록[상대]
            self.알림("진행", (순번, len(할일), 상대))
            기존 = 파일상태.get(상대)
            새정보 = {"m": 수정, "s": 크기, "o": None, "e": None}
            try:
                if 크기 > 최대크기MB * 1024 * 1024:
                    raise ValueError(f"파일이 너무 큽니다. ({크기 // 1048576}MB)")
                mask.표이름.clear()
                글 = mask.파일읽기(전체)
                if not 글 or not 글.strip():
                    raise ValueError("읽을 수 있는 글자가 없습니다.")
                이름들 |= mask.표이름 | mask.이름수집(글) | mask.문장속이름(글)
                가린글 = mask.가리기(글, 명단, 이름들, 규칙, {}, self.직위가림)
                출력 = 결과상대경로(상대, self.결과, 명단, 이름들, 규칙)
                머리 = (f"# {os.path.basename(출력)[:-3]}\n\n"
                      f"- 원본 위치: {출력[:-3]}\n"
                      f"- 원본 수정일: {datetime.datetime.fromtimestamp(수정):%Y-%m-%d %H:%M}\n"
                      f"- 변환일: {datetime.datetime.now():%Y-%m-%d %H:%M}\n\n---\n\n")
                if 기존 and 기존.get("o") and 기존["o"] != 출력:
                    try:
                        os.remove(긴경로(os.path.join(self.결과, 기존["o"])))
                    except OSError:
                        pass
                저장위치 = 긴경로(os.path.join(self.결과, 출력))
                os.makedirs(os.path.dirname(저장위치), exist_ok=True)
                with open(저장위치, "w", encoding="utf-8") as f:
                    f.write(머리 + 가린글)
                새정보["o"] = 출력
                if len(보통경로(저장위치)) > 250:
                    self.로그(f"[경로 김] {출력} : 폴더 경로가 길어 일부 프로그램에서 열리지 않을 수 있습니다.")
                if 기존:
                    변경수 += 1
                else:
                    신규수 += 1
            except Exception as 오류:
                새정보["e"] = str(오류)[:200]
                오류수 += 1
                self.로그(f"[변환 불가] {상대} : {오류}")
            파일상태[상대] = 새정보
            if 순번 % 30 == 0:
                상태저장()

        # 4. 이번에 새로 찾은 이름을 이미 변환된 파일에도 적용
        새이름 = 이름들 - 이전이름
        if 새이름 and not self.중지.is_set():
            self.알림("단계", f"새로 찾은 이름 {len(새이름)}개를 기존 변환 파일에 적용하는 중...")
            양식 = 이름양식(새이름)
            for 상대, 정보 in 파일상태.items():
                if not 정보.get("o"):
                    continue
                새출력 = 결과상대경로(상대, self.결과, 명단, 이름들, 규칙)
                기존위치 = 긴경로(os.path.join(self.결과, 정보["o"]))
                try:
                    with open(기존위치, encoding="utf-8") as f:
                        내용 = f.read()
                    새내용 = mask.직위가리기(양식.sub(mask.가림문자, 내용), self.직위가림)
                    if 새출력 != 정보["o"]:
                        새내용 = re.sub(r"^- 원본 위치: .*$", lambda _: f"- 원본 위치: {새출력[:-3]}",
                                     새내용, count=1, flags=re.M)
                        새내용 = re.sub(r"\A# .*", lambda _: f"# {os.path.basename(새출력)[:-3]}", 새내용)
                        새위치 = 긴경로(os.path.join(self.결과, 새출력))
                        os.makedirs(os.path.dirname(새위치), exist_ok=True)
                        with open(새위치, "w", encoding="utf-8") as f:
                            f.write(새내용)
                        os.remove(기존위치)
                        빈폴더정리(기존위치, self.결과)
                        정보["o"] = 새출력
                    elif 새내용 != 내용:
                        with open(기존위치, "w", encoding="utf-8") as f:
                            f.write(새내용)
                except OSError:
                    continue

        상태저장()

        # 5. 확인용 이름 목록 (실제 이름이 들어 있으므로 프로그램 폴더에만 저장)
        with open(가림목록파일, "w", encoding="utf-8") as f:
            f.write("※ 이 파일에는 실제 이름이 들어 있으므로 외부에 올리지 마십시오.\n")
            f.write("이름이 아닌 단어가 가려진 경우 명단.txt 에 '!단어' 형식으로 적으면 다음부터 가리지 않음\n\n")
            for 이름 in sorted(이름들):
                f.write(f"   {이름}\n")

        걸린시간 = int(time.time() - 시작시각)
        변경없음 = len(목록) - len(할일)
        요약 = (f"완료 : 신규 {신규수}개, 변경 {변경수}개, 삭제 {삭제수}개, "
              f"변경없음 {변경없음}개, 변환 불가 {오류수}개 (소요 {걸린시간 // 60}분 {걸린시간 % 60}초)")
        self.로그(요약)
        with open(기록파일, "w", encoding="utf-8") as f:
            f.write("\n".join(self.기록))
        self.알림("완료", 요약)


# ───────── 화면 ─────────
def 화면():
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
    from tkinter.scrolledtext import ScrolledText

    설정 = 설정읽기()
    알림함 = queue.Queue()
    작업 = {"변환기": None}

    창 = tk.Tk()
    창.title("클로드용 자료 변환")
    창.geometry("820x600")
    창.minsize(640, 460)

    틀 = ttk.Frame(창, padding=12)
    틀.pack(fill="both", expand=True)

    원본값 = tk.StringVar(value=설정["원본"])
    결과값 = tk.StringVar(value=설정["결과"])

    def 폴더선택(변수):
        경로 = filedialog.askdirectory(initialdir=변수.get())
        if 경로:
            변수.set(os.path.normpath(경로))

    for 줄, (글, 변수) in enumerate([("원본 폴더", 원본값), ("결과 폴더 (클로드용)", 결과값)]):
        ttk.Label(틀, text=글, width=18).grid(row=줄, column=0, sticky="w", pady=3)
        ttk.Entry(틀, textvariable=변수).grid(row=줄, column=1, sticky="ew", padx=6)
        ttk.Button(틀, text="변경", command=lambda v=변수: 폴더선택(v)).grid(row=줄, column=2)
    틀.columnconfigure(1, weight=1)

    기준일값 = tk.StringVar(value=설정.get("기준일", "2023-01-01"))
    기준값 = tk.StringVar(value=설정.get("기준", "수정한 날짜"))
    ttk.Label(틀, text="변환 기준일", width=18).grid(row=2, column=0, sticky="w", pady=3)
    기준줄 = ttk.Frame(틀)
    기준줄.grid(row=2, column=1, columnspan=2, sticky="w", padx=6)
    ttk.Entry(기준줄, textvariable=기준일값, width=12).pack(side="left")
    ttk.Label(기준줄, text=" 이후에 ").pack(side="left")
    ttk.Combobox(기준줄, textvariable=기준값, values=["수정한 날짜", "만든 날짜"],
                 state="readonly", width=11).pack(side="left")
    ttk.Label(기준줄, text=" 파일만 변환  (빈칸이면 전체)").pack(side="left")

    직위값 = tk.StringVar(value=설정.get("직위가림", "이름 옆만"))
    ttk.Label(틀, text="직위·직급 가림", width=18).grid(row=3, column=0, sticky="w", pady=3)
    직위줄 = ttk.Frame(틀)
    직위줄.grid(row=3, column=1, columnspan=2, sticky="w", padx=6)
    ttk.Combobox(직위줄, textvariable=직위값, values=["이름 옆만", "전부", "가리지 않음"],
                 state="readonly", width=11).pack(side="left")
    ttk.Label(직위줄, text=" 이름 옆만 : 조직도·연락망의 '팀장 ○○' 등만 가림 (사규 본문 '팀장은'은 유지)").pack(side="left")

    단추줄 = ttk.Frame(틀)
    단추줄.grid(row=4, column=0, columnspan=3, sticky="ew", pady=10)
    시작단추 = ttk.Button(단추줄, text="▶ 시작")
    중지단추 = ttk.Button(단추줄, text="■ 중지", state="disabled")
    시작단추.pack(side="left", ipadx=14, ipady=4)
    중지단추.pack(side="left", padx=6, ipady=4)

    def 열기(경로):
        if not os.path.exists(경로):
            if 경로.endswith(".txt"):
                open(경로, "a", encoding="utf-8").close()
            else:
                os.makedirs(경로, exist_ok=True)
        if 윈도우:
            os.startfile(경로)

    ttk.Button(단추줄, text="결과 폴더 열기", command=lambda: 열기(결과값.get())).pack(side="right")
    ttk.Button(단추줄, text="가림목록 보기", command=lambda: 열기(가림목록파일)).pack(side="right", padx=4)
    ttk.Button(단추줄, text="제외 폴더 편집", command=lambda: (제외목록읽기(), 열기(제외목록파일))).pack(side="right")
    ttk.Button(단추줄, text="명단 편집", command=lambda: 열기(mask.명단파일)).pack(side="right", padx=4)

    단계글 = tk.StringVar(value="시작 단추를 누르면 변환을 시작합니다.")
    ttk.Label(틀, textvariable=단계글).grid(row=5, column=0, columnspan=3, sticky="w")
    진행막대 = ttk.Progressbar(틀, mode="determinate")
    진행막대.grid(row=6, column=0, columnspan=3, sticky="ew", pady=6)

    기록창 = ScrolledText(틀, height=18, font=("맑은 고딕", 9))
    기록창.grid(row=7, column=0, columnspan=3, sticky="nsew")
    틀.rowconfigure(7, weight=1)

    def 기록추가(글):
        기록창.insert("end", 글 + "\n")
        기록창.see("end")

    def 시작():
        원본, 결과 = 원본값.get().strip(), 결과값.get().strip()
        if not os.path.isdir(원본):
            messagebox.showerror("확인", f"원본 폴더가 없습니다.\n{원본}")
            return
        if 같은위치(원본) == 같은위치(결과) or 같은위치(원본).startswith(같은위치(결과) + os.sep):
            messagebox.showerror("확인", "결과 폴더는 원본 폴더와 같거나 원본 폴더를 포함할 수 없습니다.")
            return
        기준일 = 기준일값.get().strip()
        try:
            기준시각(기준일)
        except ValueError:
            messagebox.showerror("확인", "기준일은 2023-01-01 형식으로 입력하십시오.")
            return
        json저장(설정파일, {"원본": 원본, "결과": 결과, "기준일": 기준일, "기준": 기준값.get(),
                           "직위가림": 직위값.get()})
        기록창.delete("1.0", "end")
        시작단추.config(state="disabled")
        중지단추.config(state="normal")
        진행막대.config(value=0)
        변환 = 변환기(원본, 결과, lambda 종류, 내용: 알림함.put((종류, 내용)), 기준일, 기준값.get(), 직위값.get())
        작업["변환기"] = 변환

        def 돌리기():
            try:
                변환.실행()
            except Exception as 오류:
                알림함.put(("완료", f"오류로 중단되었습니다: {오류}"))
        threading.Thread(target=돌리기, daemon=True).start()

    def 중지():
        if 작업["변환기"]:
            작업["변환기"].중지.set()
            단계글.set("중지하는 중... (현재 파일 처리 후 멈춥니다)")

    시작단추.config(command=시작)
    중지단추.config(command=중지)

    def 알림확인():
        try:
            while True:
                종류, 내용 = 알림함.get_nowait()
                if 종류 == "로그":
                    기록추가(내용)
                elif 종류 == "단계":
                    단계글.set(내용)
                elif 종류 == "진행":
                    순번, 전체, 이름 = 내용
                    진행막대.config(maximum=max(전체, 1), value=순번)
                    단계글.set(f"변환 중 {순번}/{전체} : {이름[-60:]}")
                elif 종류 == "완료":
                    단계글.set(내용)
                    진행막대.config(value=진행막대["maximum"])
                    시작단추.config(state="normal")
                    중지단추.config(state="disabled")
                    작업["변환기"] = None
        except queue.Empty:
            pass
        창.after(200, 알림확인)

    def 닫기():
        if 작업["변환기"] and not messagebox.askyesno("확인", "변환 중입니다. 종료하시겠습니까?\n(다음 실행 때 이어서 변환합니다)"):
            return
        if 작업["변환기"]:
            작업["변환기"].중지.set()
        창.destroy()

    창.protocol("WM_DELETE_WINDOW", 닫기)
    알림확인()
    창.mainloop()


if __name__ == "__main__":
    if "--cli" in sys.argv:  # 화면 없이 실행 : python sync.py --cli 원본 결과
        인자 = sys.argv[sys.argv.index("--cli") + 1:]
        설정 = 설정읽기()
        원본 = 인자[0] if len(인자) > 0 else 설정["원본"]
        결과 = 인자[1] if len(인자) > 1 else 설정["결과"]
        기준일 = 인자[2] if len(인자) > 2 else 설정["기준일"]
        변환기(원본, 결과, lambda 종류, 내용: print(내용) if 종류 == "로그" else None,
             기준일, 설정["기준"], 설정["직위가림"]).실행()
    else:
        try:
            화면()
        except Exception as 오류:
            with open(os.path.join(기준폴더, "오류.txt"), "w", encoding="utf-8") as f:
                f.write(f"프로그램 실행 중 오류가 발생했습니다.\n{오류}\n")
            if 윈도우:
                import ctypes
                ctypes.windll.user32.MessageBoxW(0, f"프로그램 실행 중 오류가 발생했습니다.\n{오류}", "클로드용 자료 변환", 0x10)
