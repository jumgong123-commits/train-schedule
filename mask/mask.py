# -*- coding: utf-8 -*-
"""
사규 개인정보 가림 프로그램

- '입력' 폴더의 파일(.docx, .hwpx, .txt)을 읽어
  이름, 전화번호, 팀명, 이메일 등을 ○○ 으로 바꾼 후
  '결과' 폴더에 .txt 파일로 저장한다.
- 추가 설치 프로그램 없이 파이썬만 있으면 실행된다.
- 인터넷 연결을 사용하지 않는다. (내 PC 안에서만 처리)
"""

import os
import re
import sys
import zipfile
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


def 파일읽기(경로):
    확장자 = os.path.splitext(경로)[1].lower()
    if 확장자 == ".docx":
        return docx읽기(경로)
    if 확장자 == ".hwpx":
        return hwpx읽기(경로)
    if 확장자 in (".txt", ".md"):
        return 글읽기(경로)
    return None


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
        if 확장자 == ".hwp":
            print(f"[제외] {파일} : 한글에서 '다른 이름으로 저장' → .hwpx 또는 .docx 로 저장 후 다시 넣으십시오.")
            continue
        try:
            글 = 파일읽기(경로)
        except Exception as 오류:
            print(f"[오류] {파일} : 읽을 수 없습니다. ({오류})")
            continue
        if 글 is None:
            print(f"[제외] {파일} : 지원하지 않는 형식입니다. (.docx, .hwpx, .txt 만 가능)")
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
