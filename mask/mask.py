# -*- coding: utf-8 -*-
"""
사규 개인정보 가림 프로그램

- '입력' 폴더의 파일(한글, 워드, 엑셀, PDF, 메모장)을 읽어
  이름, 전화번호, 팀명, 이메일 등을 ○○ 으로 바꾼 후
  '결과' 폴더에 .txt 파일로 저장한다.
- 파이썬만 설치되어 있으면 실행된다. (필요한 부품은 lib 폴더에 포함)
- 인터넷 연결을 사용하지 않는다. (내 PC 안에서만 처리)
"""

import glob
import os
import re
import struct
import sys
import zipfile
import zlib
import xml.etree.ElementTree as ET

# ───────── 설정 ─────────
가림문자 = "○○"
전화가림 = "000-0000-0000"

# 이름 뒤에 오는 직위·직급 (이 단어 앞의 2~4글자를 이름으로 보고 가림)
직위목록 = [
    "사장", "부사장", "전무", "상무", "본부장", "처장", "실장",
    "단장", "부장", "차장", "과장", "대리", "주임", "사원", "팀장", "소장",
    "센터장", "파트장", "기관사", "반장", "조장",
]

# 팀명 끝말 (이 단어로 끝나는 말을 ○○팀 처럼 가림)
조직끝말 = ["팀", "사업소", "사무소", "분소"]

# 팀으로 끝나지만 팀명이 아닌 일반 단어 (가리지 않음)
제외단어 = ["스팀", "드림팀", "각팀", "전팀", "본팀", "타팀", "해당팀", "소속팀", "담당팀", "관련팀"]

# ───────── 폴더 ─────────
기준폴더 = os.path.dirname(os.path.abspath(__file__))
입력폴더 = os.path.join(기준폴더, "입력")
결과폴더 = os.path.join(기준폴더, "결과")
명단파일 = os.path.join(기준폴더, "명단.txt")

# lib 폴더의 부품(PDF, 한글, 엑셀 읽기용)을 불러올 수 있도록 등록
for 부품 in glob.glob(os.path.join(기준폴더, "lib", "*.whl")):
    sys.path.insert(0, 부품)

# 엑셀 표에서 이 제목이 붙은 열은 내용 전체를 가림
이름열제목 = ["성명", "이름", "작성자", "담당자", "검토자", "승인자", "책임자", "연락처",
          "전화", "휴대폰", "핸드폰", "이메일", "소속", "부서", "팀명", "사번"]


def 글읽기(경로):
    """메모장 저장 방식(UTF-8, ANSI)과 관계없이 읽는다."""
    for 방식 in ("utf-8-sig", "cp949"):
        try:
            with open(경로, encoding=방식) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
    with open(경로, encoding="utf-8", errors="ignore") as f:
        return f.read()


def 명단읽기():
    if not os.path.exists(명단파일):
        return []
    단어들 = []
    for 줄 in 글읽기(명단파일).splitlines():
        줄 = 줄.strip()
        if 줄 and not 줄.startswith("#"):
            단어들.append(줄)
    # 긴 단어부터 바꿔야 '홍길' 보다 '홍길동'이 먼저 처리됨
    return sorted(set(단어들), key=len, reverse=True)


def 규칙만들기():
    직위 = "|".join(sorted(직위목록, key=len, reverse=True))
    조직 = "|".join(sorted(조직끝말, key=len, reverse=True))
    return [
        ("주민번호", re.compile(r"\d{6}\s?-\s?[1-4]\d{6}"), "000000-0000000"),
        ("이메일", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "○○@○○"),
        ("전화번호", re.compile(
            r"(?<!\d)(0\d{1,2})[-.)\s]?\d{3,4}[-.\s]?\d{4}(?!\d)"), 전화가림),
        ("내선번호", re.compile(r"(내선|☎)\s*:?\s*\d{3,5}"), r"\1 0000"),
        ("이름(항목명 뒤)", re.compile(
            r"((?:성명|이름|작성자|담당자|검토자|승인자|입회자|확인자)\s*[:：]\s*)[가-힣]{2,4}(?![가-힣])"),
            r"\1" + 가림문자),
        ("이름(직위 앞)", re.compile(
            r"(?<![가-힣])[가-힣]{2,4}(?=\s?(" + 직위 + r"))"), 가림문자),
        ("팀명", re.compile(
            r"(?<![가-힣A-Za-z0-9])[가-힣A-Za-z0-9]{1,10}(" + 조직 + r")"),
            lambda m: m.group(0) if m.group(0) in 제외단어 else 가림문자 + m.group(1)),
    ]


def 가리기(글, 명단, 규칙, 집계):
    for 단어 in 명단:
        개수 = 글.count(단어)
        if 개수:
            글 = 글.replace(단어, 가림문자)
            집계["명단"] = 집계.get("명단", 0) + 개수
    for 이름, 패턴, 바꿀말 in 규칙:
        글, 개수 = 패턴.subn(바꿀말, 글)
        if 개수:
            집계[이름] = 집계.get(이름, 0) + 개수
    return 글


def 태그이름(요소):
    return 요소.tag.rsplit("}", 1)[-1]


def xml문단(데이터, 문단태그, 글태그):
    """XML에서 문단 단위로 글자를 모은다. (표 안의 글자 포함)"""
    뿌리 = ET.fromstring(데이터)
    문단들 = []
    for 요소 in 뿌리.iter():
        if 태그이름(요소) != 문단태그:
            continue
        조각 = []
        for 하위 in 요소.iter():
            이름 = 태그이름(하위)
            if 이름 == 글태그:
                조각.append("".join(하위.itertext()))
            elif 이름 == "tab":
                조각.append("\t")
        줄 = "".join(조각)
        # 표 안에 문단이 겹쳐 있으면 같은 글이 반복되므로 바깥 문단만 사용
        if 줄.strip() and not any(태그이름(c) == 문단태그 for c in 요소.iter() if c is not 요소):
            문단들.append(줄)
    return 문단들


def docx읽기(경로):
    결과 = []
    with zipfile.ZipFile(경로) as z:
        이름들 = z.namelist()
        순서 = [n for n in 이름들 if re.match(r"word/header\d*\.xml", n)]
        순서 += ["word/document.xml"]
        순서 += [n for n in 이름들 if re.match(r"word/footer\d*\.xml", n)]
        for 이름 in 순서:
            if 이름 in 이름들:
                결과 += xml문단(z.read(이름), "p", "t")
    return "\n".join(결과)


def hwpx읽기(경로):
    결과 = []
    with zipfile.ZipFile(경로) as z:
        구역들 = sorted(
            (n for n in z.namelist() if re.match(r"Contents/section\d+\.xml", n)),
            key=lambda n: int(re.findall(r"\d+", n)[0]),
        )
        for 이름 in 구역들:
            결과 += xml문단(z.read(이름), "p", "t")
    return "\n".join(결과)


# ───────── 한글(.hwp) ─────────
def hwp문단글(자료):
    """HWP 문단 글자 레코드에서 글자만 꺼낸다."""
    한줄 = bytearray()
    j = 0
    while j + 2 <= len(자료):
        코드 = struct.unpack_from("<H", 자료, j)[0]
        if 코드 >= 32:
            한줄 += 자료[j:j + 2]
            j += 2
        elif 코드 in (0, 10, 13) or 24 <= 코드 <= 31:
            if 코드 == 10:
                한줄 += "\n".encode("utf-16-le")
            j += 2
        else:
            if 코드 == 9:
                한줄 += "\t".encode("utf-16-le")
            j += 16
    return 한줄.decode("utf-16-le", errors="ignore")


def hwp읽기(경로):
    import olefile
    if not olefile.isOleFile(경로):
        raise ValueError("한글 문서 형식이 아닙니다.")
    ole = olefile.OleFileIO(경로)
    try:
        머리 = ole.openstream("FileHeader").read()
        속성 = struct.unpack_from("<I", 머리, 36)[0]
        if 속성 & 2:
            raise ValueError("암호가 설정된 문서입니다. 한글에서 암호를 해제한 후 다시 넣으십시오.")
        if 속성 & 4:
            raise ValueError("배포용 문서입니다. 한글에서 배포용 해제 또는 .hwpx 저장 후 다시 넣으십시오.")
        압축 = 속성 & 1
        구역들 = [p for p in ole.listdir() if len(p) == 2 and p[0] == "BodyText"]
        구역들.sort(key=lambda p: int(re.sub(r"\D", "", p[1]) or 0))
        문단들 = []
        for 구역 in 구역들:
            자료 = ole.openstream(구역).read()
            if 압축:
                자료 = zlib.decompress(자료, -15)
            i = 0
            while i + 4 <= len(자료):
                머리값 = struct.unpack_from("<I", 자료, i)[0]
                i += 4
                종류 = 머리값 & 0x3FF
                크기 = (머리값 >> 20) & 0xFFF
                if 크기 == 0xFFF:
                    크기 = struct.unpack_from("<I", 자료, i)[0]
                    i += 4
                if 종류 == 67:  # 문단 글자
                    줄 = hwp문단글(자료[i:i + 크기])
                    if 줄.strip():
                        문단들.append(줄)
                i += 크기
        return "\n".join(문단들)
    finally:
        ole.close()


# ───────── 엑셀(.xlsx, .xls) ─────────
def 표가리기(표):
    """첫 줄(제목줄)에 '성명', '연락처' 등이 있으면 그 열의 내용을 모두 가린다."""
    가릴열 = set()
    for 행번호, 행 in enumerate(표[:5]):  # 제목줄은 위쪽 5줄 안에서 찾음
        for 열, 값 in enumerate(행):
            값 = re.sub(r"\s", "", str(값))
            if 값 and any(값.startswith(제목) for 제목 in 이름열제목):
                가릴열.add((열, 행번호))
    결과 = []
    for 행번호, 행 in enumerate(표):
        새행 = list(행)
        for 열, 제목행 in 가릴열:
            if 행번호 > 제목행 and 열 < len(새행) and str(새행[열]).strip():
                새행[열] = 가림문자
        결과.append(새행)
    return 결과


def 표글(시트이름, 표):
    줄들 = [f"[시트: {시트이름}]"]
    for 행 in 표가리기(표):
        if any(str(v).strip() for v in 행):
            줄들.append("\t".join(str(v) for v in 행).rstrip())
    return "\n".join(줄들)


def 열번호(칸주소):
    글자 = re.match(r"[A-Z]+", 칸주소).group(0)
    값 = 0
    for ch in 글자:
        값 = 값 * 26 + (ord(ch) - 64)
    return 값 - 1


def xlsx읽기(경로):
    if not zipfile.is_zipfile(경로):
        raise ValueError("암호가 설정된 파일이거나 엑셀 형식이 아닙니다. 암호 해제 후 다시 넣으십시오.")
    결과 = []
    with zipfile.ZipFile(경로) as z:
        공유글 = []
        if "xl/sharedStrings.xml" in z.namelist():
            for si in ET.fromstring(z.read("xl/sharedStrings.xml")):
                공유글.append("".join(t.text or "" for t in si.iter() if 태그이름(t) == "t"))
        연결 = {}
        for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels")):
            대상 = r.get("Target").lstrip("/")
            연결[r.get("Id")] = 대상 if 대상.startswith("xl/") else "xl/" + 대상
        for 시트 in ET.fromstring(z.read("xl/workbook.xml")).iter():
            if 태그이름(시트) != "sheet":
                continue
            rid = [v for k, v in 시트.attrib.items() if k.endswith("}id")][0]
            표 = []
            for 행 in ET.fromstring(z.read(연결[rid])).iter():
                if 태그이름(행) != "row":
                    continue
                값들 = []
                for 칸 in 행:
                    if 태그이름(칸) != "c":
                        continue
                    위치 = 열번호(칸.get("r")) if 칸.get("r") else len(값들)
                    while len(값들) < 위치:
                        값들.append("")
                    형식 = 칸.get("t")
                    값 = ""
                    for 하위 in 칸:
                        if 태그이름(하위) == "v":
                            값 = 하위.text or ""
                        elif 태그이름(하위) == "is":
                            값 = "".join(t.text or "" for t in 하위.iter() if 태그이름(t) == "t")
                    if 형식 == "s" and 값.isdigit():
                        값 = 공유글[int(값)]
                    값들.append(값)
                표.append(값들)
            결과.append(표글(시트.get("name"), 표))
    return "\n\n".join(결과)


def xls읽기(경로):
    import xlrd
    책 = xlrd.open_workbook(경로)
    결과 = []
    for 시트 in 책.sheets():
        표 = []
        for r in range(시트.nrows):
            행 = []
            for v in 시트.row_values(r):
                if isinstance(v, float) and v.is_integer():
                    v = int(v)
                행.append(v)
            표.append(행)
        결과.append(표글(시트.name, 표))
    return "\n\n".join(결과)


# ───────── PDF ─────────
def pdf읽기(경로):
    import logging
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    from pypdf import PdfReader
    문서 = PdfReader(경로)
    if 문서.is_encrypted:
        try:
            문서.decrypt("")
        except Exception:
            raise ValueError("암호가 설정된 PDF입니다. 암호 해제 후 다시 넣으십시오.")
    쪽들 = []
    for 번호, 쪽 in enumerate(문서.pages, 1):
        쪽들.append(f"[{번호}쪽]\n" + (쪽.extract_text() or ""))
    글 = "\n\n".join(쪽들)
    if len(re.sub(r"\[\d+쪽\]|\s", "", 글)) < 20:
        raise ValueError("글자를 읽을 수 없는 PDF입니다. (스캔 이미지 문서로 판단됨)")
    return 글


def 파일읽기(경로):
    확장자 = os.path.splitext(경로)[1].lower()
    읽기함수 = {
        ".docx": docx읽기,
        ".hwpx": hwpx읽기,
        ".hwp": hwp읽기,
        ".xlsx": xlsx읽기,
        ".xlsm": xlsx읽기,
        ".xls": xls읽기,
        ".pdf": pdf읽기,
        ".txt": 글읽기,
        ".csv": 글읽기,
        ".md": 글읽기,
    }.get(확장자)
    return 읽기함수(경로) if 읽기함수 else None


def main():
    os.makedirs(입력폴더, exist_ok=True)
    os.makedirs(결과폴더, exist_ok=True)

    명단 = 명단읽기()
    규칙 = 규칙만들기()
    파일들 = sorted(os.listdir(입력폴더))

    print("=" * 50)
    print(" 개인정보 가림 처리 시작")
    print(" 명단 단어 수 :", len(명단))
    print("=" * 50)

    if not 파일들:
        print("'입력' 폴더에 파일이 없습니다.")
        return

    for 파일 in 파일들:
        경로 = os.path.join(입력폴더, 파일)
        if not os.path.isfile(경로):
            continue
        확장자 = os.path.splitext(파일)[1].lower()
        if 확장자 in (".doc", ".ppt", ".pptx"):
            print(f"[제외] {파일} : 워드(.docx) 또는 PDF로 저장한 후 다시 넣으십시오.")
            continue
        if 파일.startswith("~$"):  # 열려 있는 오피스 문서의 임시파일
            continue
        try:
            글 = 파일읽기(경로)
        except Exception as 오류:
            print(f"[오류] {파일} : {오류}")
            continue
        if 글 is None:
            print(f"[제외] {파일} : 지원하지 않는 형식입니다. (한글, 워드, 엑셀, PDF, 메모장만 가능)")
            continue

        집계 = {}
        결과글 = 가리기(글, 명단, 규칙, 집계)
        저장이름 = os.path.splitext(파일)[0] + "_가림.txt"
        with open(os.path.join(결과폴더, 저장이름), "w", encoding="utf-8") as f:
            f.write(결과글)

        내역 = ", ".join(f"{k} {v}건" for k, v in 집계.items()) or "가림 대상 없음"
        print(f"[완료] {파일} → 결과\\{저장이름}")
        print(f"        ({내역})")

    print("=" * 50)
    print(" 처리 완료. '결과' 폴더의 파일을 열어 남은 개인정보가 없는지 반드시 확인하십시오.")
    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except Exception as 오류:
        print("실행 중 오류가 발생했습니다:", 오류)
        sys.exit(1)
