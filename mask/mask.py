# -*- coding: utf-8 -*-
"""
사규 개인정보 가림 프로그램

- '입력' 폴더의 파일(한글, 워드, 엑셀, PDF, 메모장)을 읽어
  이름, 전화번호, 이메일 등을 ○○ 으로 바꾼 후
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
    "사장", "부사장", "전무", "상무", "이사", "감사", "고문", "본부장", "처장",
    "실장", "단장", "부장", "차장", "과장", "계장", "대리", "주임", "사원",
    "팀장", "소장", "센터장", "파트장", "그룹장", "역장", "부역장", "기관사",
    "관제사", "정비원", "반장", "조장", "직장", "선임", "책임", "수석", "매니저",
    "프로", "위원", "위원장", "대표", "원장", "국장", "주무관", "사무관",
    "기사", "감독", "감독관", "담당관", "교수", "박사", "선생", "님", "씨",
    "주사", "주사보", "서기", "서기보", "서기관", "이사관", "부이사관", "실무관",
    "연구관", "연구사", "지도사", "역무원", "운전원", "기능원", "사무원", "직원",
    "차석", "부팀장", "부소장", "부센터장", "파트리더", "그룹리더", "부단장",
]

# 직급 표시 (예: 사무5급, 사무 6급, 기술7급, 6급, 3직급) - 앞뒤의 3글자 단어를 이름으로 봄
직급양식 = r"(?:[가-힣]{1,4}\s?)?\d{1,2}\s?(?:직급|급)"

# 조직도·연락망에서 이름 옆에 있으면 함께 가리는 직위 (사규 본문의 직위는 그대로 둠)
가릴직위 = [
    "사장", "부사장", "전무", "상무", "이사", "본부장", "처장", "부처장", "실장", "단장",
    "부단장", "부장", "차장", "과장", "계장", "대리", "주임", "사원", "팀장", "부팀장",
    "소장", "부소장", "센터장", "부센터장", "파트장", "그룹장", "역장", "부역장", "반장",
    "조장", "직장", "주무관", "사무관", "주사", "주사보", "서기", "서기보", "서기관",
    "원장", "국장", "차석", "위원장", "기관사", "관제사", "정비원", "선임", "책임", "수석",
]

빈칸 = "[ \t\u3000]"  # 줄바꿈을 뺀 띄어쓰기

# 이름 앞에 오는 항목명 (예: 작성자 홍길동, 결재 홍길동)
항목목록 = [
    "성명", "이름", "작성자", "작성", "담당자", "담당", "검토자", "검토", "승인자",
    "승인", "결재", "입회자", "확인자", "확인", "점검자", "보고자", "조사자",
    "신고자", "대표자", "대표이사", "책임자", "관리자", "위원장", "참석자", "참석",
    "대상자", "근무자", "작업자", "감독자", "교육생", "수강자", "이수자", "신청자",
    "평가자", "피평가자", "면담자", "작업책임자", "현장대리인", "성 명", "이 름",
]

# 한국 성씨 (이름 판단에 사용)
성씨 = set(
    "김이박최정강조윤장임한오서신권황안송전홍유고문양손배백허남심노하곽성차주"
    "우구민류나진지엄채원천방공현함변염여추도소석선설마길연위표명기반라왕금옥"
    "육인맹제모탁국어은편용예경봉"
)
복성 = ["남궁", "황보", "제갈", "선우", "독고", "사공", "서문"]

# 이 글자로 끝나는 3글자 단어는 이름이 아닌 것으로 봄 (조사, 조직 단위 등)
이름아닌끝글자 = set("는을를의에와과도로께님씨들등반부팀실처청회단측별계내외적시장으")

# 성씨로 시작하지만 이름이 아닌 단어 (가리지 않음)
이름제외 = set("""
이사회 이사장 이용자 이해도 이동식 이수자 이행도 정비사 정비원 정기적 정상적 정밀도
정보화 정류장 정거장 정차역 정지선 안전성 안전도 안전화 안전모 안전대 안전망 안전띠
안전원 안전팀 장비류 장기적 전동차 전기실 전차선 전원부 전산화 전담자 전문가 전체적
전반적 전용선 전도성 조사자 조직도 조정실 조명등 조치자 신호기 신호등 신호수 신규자
신청서 신고서 신고자 신입생 변전소 변경안 공사장 공사비 공정성 공무원 공기질 공휴일
공급자 공통적 관제사 관리자 관계자 관계법 기관사 기계실 기술자 기본적 기준치 기록부
기계류 소화기 소화전 소방서 소방관 소속장 소유자 소요량 방호벽 방진복 방독면 방송실
방음벽 시설물 시행일 시운전 차량기 차단기 차선책 하부청 하청업 하도급 하절기 동절기
우천시 우선적 우회로 감독자 감시자 강제적 고소작 고압선 고정식 구조물 구급차 구간별
국토부 국가적 금지구 남자용 여자용 노동부 노동자 노후화 도급인 도급사 문서화 반기별
반복적 배전반 배관공 사용자 사업주 사업장 사무실 사무소 사전에 서명란 석면제 선로변
설비별 송전선 수급인 수급사 수시로 심사자 양중기 엄격히 오작동 원청사 원하청 위험성
위험물 위원회 위원장 유해성 유해물 유지보 윤활유 임시적 임직원 제조사 제작사 주기적
지하철 지정된 진단서 천장부 최종적 최소한 추락방 표준화 표지판 한계선 한도액 허가서
현장별 협력사 홍보물 황사시 경영자 경영진 경고등 경보기 명령서 명세서 명시된 연구원
연구소 연락처 연면적 예방적 예산안 용역사 원인자 인허가 인력별 인수자 인계자 인증서
제출자 책임자 차량용 대표자 대표이사 위탁자 직무별 직원용 근로자 감사실 지도자 지원자
진행자 지휘자 감리자 감리원 공급원 전문의 보건의 산업의 성과급 성능별 왕복형 육안검
안내판 안내서 안내원 방역복 방수포 고객님 손님들 선임자 선임된 수급자 문제점 이상치
기안자 신청인 신고인 작성자 결재자 검토자 승인자 협조자 시행일 접수일 수신자 발신자
참조자 배부처 공개여 담당자 확인자 보고서 회의록 기안일 시행처 전결권 안전용 사무용 공사용 교육용 현장용 관리용 개인용 정비용 사무직 기술직 기능직 운영직
공무직 계약직 정규직 별정직 사무원 기능원 운전원 전직원 정년퇴 신규직 경력직 주사보
서기보 서기관 이사관 실무관 연구관 연구사 지도사 사무관 주무관 역무원 차석급 이상만
정도만 서약서 신청서 계획서 확인서 동의서 각서는 명세서 결과서 요청서 통보서 수료증 증명서
서명란 서식은 서류는 서류를 정도는 정도의 이상만 이상은 이하는 전원은 전원이 전원의
이상의 이하의 이내에 이외의 이전의 이후의 정해진 정하는 정한다 정하여 장소에 신속히
구성원 조합원 노조원 공무원 방문자 임대인 임차인 대리인 보증인 위탁인 수탁자 신청인
선임한 위촉한 위촉된 해당자 전파자 고객사 주관사 시공사 시행사 설계사 감리사 강사진
보호자 보조자 운전자 운영자 운용자 사망자 부상자 재해자 피해자 가해자 목격자 발견자
신청자 작업중 공동체 공용부 공유된 위반자 위반시 위반한 유족은 유관부 반출입 반입시
전파시 전달자 조치시 조합장 원인을 원칙적 원칙은 소관부 성실히 성실한 성과를 정확히
""".split())



# ───────── 폴더 ─────────
기준폴더 = os.path.dirname(os.path.abspath(__file__))
입력폴더 = os.path.join(기준폴더, "입력")
결과폴더 = os.path.join(기준폴더, "결과")
명단파일 = os.path.join(기준폴더, "명단.txt")

# lib 폴더의 부품(PDF, 한글, 엑셀 읽기용)을 불러올 수 있도록 등록
for 부품 in glob.glob(os.path.join(기준폴더, "lib", "*.whl")):
    sys.path.insert(0, 부품)

# 엑셀 표에서 이 제목이 붙은 열은 내용 전체를 가림
표이름 = set()  # 엑셀 성명 열에서 찾은 이름

이름열제목 = ["성명", "이름", "작성자", "담당자", "검토자", "승인자", "책임자", "연락처",
          "전화", "휴대폰", "핸드폰", "이메일", "사번", "대상자", "근무자", "작업자",
          "참석자", "교육생", "수강자", "이수자", "신청자", "감독자", "점검자", "직원명",
          "사원명", "HP", "Tel", "TEL", "e-mail", "E-mail", "메일"]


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
        if not 줄 or 줄.startswith("#"):
            continue
        if 줄.startswith("!"):  # !단어 : 이름으로 오인된 단어는 가리지 않음
            이름제외.add(줄[1:].strip())
        else:
            단어들.append(줄)
    # 긴 단어부터 바꿔야 '홍길' 보다 '홍길동'이 먼저 처리됨
    return sorted(set(단어들), key=len, reverse=True)


# 성씨로 시작하는 흔한 두 글자 낱말 (예: '이상은' = 이상 + 은 → 이름 아님)
흔한낱말 = set("""
이상 이하 이내 이외 이전 이후 전원 전체 전부 정도 기타 현재 현장 공사 공정 안전 정비
장비 시설 신규 조치 조직 사고 사업 사항 사용 사전 원칙 원인 우선 구성 구간 기준 기간
기관 기술 기록 방법 방안 방침 소속 소방 소관 진행 지원 지정 지시 주의 주요 주간 주기
차량 차단 하부 하자 한도 허가 홍보 경우 경영 연간 연도 연락 예방 예산 용도 위험 위원
위반 유지 유해 인원 인력 임시 임원 제출 제외 제도 제한 최종 최소 추가 표준 변경 반기
배치 설비 성능 손상 수급 수시 심사 양식 여부 오류 육안 노후 도급 마감 명령 문서 민원
서류 서약 서명 설치 성과 신청 신고 신호 심의 고장 고객 공지 공단 구역 국가 금지 남녀
도면 동절 마을 명단 문제 반영 방문 백업 변전 보건 봉사 부서 사내 사외 상시 석면 선로
선정 성별 소요 송부 수립 승인 시간 시험 신속 심야 양호 엄수 여름 연장 영업 옥외 왕복
우천 운행 원본 유사 육성 은퇴 인계 인수 임대 장소 장애 전기 전달 전문 점검 정기 정밀
정보 제공 조건 조사 조정 좌측 주말 지역 지하 진단 차기 천장 추락 탁송 편성 표시 하절
한국 함께 해당 허용 현황 화재 황사 회의
""".split())


def 이름같음(단어):
    """3글자(복성은 4글자) 한글이고 성씨로 시작하면 이름으로 본다."""
    if 단어 in 이름제외:
        return False
    if len(단어) == 3 and 단어[:2] in 흔한낱말 and 단어[2] in "은는이가을를의도만로와과에":
        return False
    if len(단어) == 3 and 단어[0] in 성씨:
        return 단어[-1] not in 이름아닌끝글자
    if len(단어) == 4 and 단어[:2] in 복성:
        return True
    return False


def 붙여쓰기(글):
    """'홍 길 동', '홍  길동' 처럼 글자 사이를 띄어 쓴 이름을 '홍길동'으로 붙인다."""
    # 한 글자씩 띄운 세 글자 (예: 홍 길 동)
    글 = re.sub(r"(?<![가-힣])([가-힣])" + 빈칸 + r"{1,4}([가-힣])" + 빈칸 + r"{1,4}([가-힣])(?![가-힣])",
               r"\1\2\3", 글)
    # 칸에 '홍 길동' 만 있는 경우 (뒤에 괄호 직위는 허용)
    줄들 = []
    for 줄 in 글.split("\n"):
        칸들 = []
        for 칸 in 줄.split("\t"):
            칸들.append(re.sub(r"^(\s*)([가-힣])" + 빈칸 + r"{1,4}([가-힣]{2})(\s*(?:[(\[].{0,15}[)\]])?\s*)$",
                              r"\1\2\3\4", 칸))
        줄들.append("\t".join(칸들))
    return "\n".join(줄들)


def 이름정규식(이름들):
    """이름 목록으로 찾기 양식을 만든다. 글자 사이 띄어쓰기도 같은 이름으로 봄 (홍 길 동)"""
    조각 = [(빈칸 + "*").join(map(re.escape, 이름)) for 이름 in sorted(이름들, key=len, reverse=True)]
    return re.compile(r"(?<![가-힣])(?:" + "|".join(조각) + ")")


def 직위정규식():
    조각 = [(빈칸 + "?").join(직위) for 직위 in sorted(가릴직위, key=len, reverse=True)]
    return re.compile(r"(?<![가-힣])(?:" + "|".join(조각) + r")(?![가-힣](?<![은는이가을를의에도만와과께님으로]))"
                      r"|" + 직급양식)


def 직위가리기(글, 방식="이름 옆만"):
    """처장·팀장·부장·사무5급 같은 직위·직급을 가린다.
    이름 옆만 : 이름(○○)이 있는 줄과 그 바로 앞뒤의 짧은 줄(조직도·연락망 칸)만 가림
    전부     : 문서 전체의 직위·직급을 가림"""
    if 방식 not in ("이름 옆만", "전부"):
        return 글
    양식 = 직위정규식()
    if 방식 == "전부":
        return 양식.sub(가림문자, 글)
    줄들 = 글.split("\n")
    대상 = set()
    for i, 줄 in enumerate(줄들):
        if 가림문자 not in 줄 or re.fullmatch(r"[\s\d\-()○]*", 줄.replace(전화가림, "")) and 전화가림 in 줄:
            continue  # 이름이 없는 줄, 전화번호만 있는 줄은 제외
        대상.add(i)
        for 방향 in (-1, 1):  # 바로 앞뒤의 빈 줄이 아닌 짧은 줄
            j = i + 방향
            while 0 <= j < len(줄들) and not 줄들[j].strip():
                j += 방향
            if 0 <= j < len(줄들) and len(줄들[j].strip()) <= 25:
                대상.add(j)
    for i in 대상:
        줄들[i] = 양식.sub(가림문자, 줄들[i])
    return "\n".join(줄들)


def 이름수집(글):
    """글 속에서 이름이 쓰이는 자리(직위 앞, 항목명 뒤, 단독 칸 등)를 찾아 이름을 모은다."""
    붙인글 = 붙여쓰기(글)
    if 붙인글 != 글:
        return 이름수집1(글) | 이름수집1(붙인글)
    return 이름수집1(글)


def 이름수집1(글):
    직위 = "|".join(sorted(직위목록, key=len, reverse=True))
    항목 = "|".join(sorted(항목목록, key=len, reverse=True))
    후보 = set()
    양식들 = [
        # 홍길동 과장, 홍길동과장, 홍길동님
        r"(?<![가-힣])([가-힣]{3,4})\s?(?:" + 직위 + r")",
        # 작성자 홍길동, 결재: 홍길동
        r"(?:" + 항목 + r")\s*[:：]?\s*([가-힣]{3,4})(?![가-힣])",
        # (홍길동)
        r"[(\[]\s*([가-힣]{3,4})\s*[)\]]",
        # 홍길동 외 3명
        r"(?<![가-힣])([가-힣]{3,4})\s*외\s*\d+\s*(?:명|인)",
        # 홍길동 (인), 홍길동 (서명)
        r"(?<![가-힣])([가-힣]{3,4})\s*[(]?\s*(?:인|서명|印)\s*[)]",
        # 사무5급 홍길동, 6급 홍길동
        직급양식 + r"[\s,:/)\]]*([가-힣]{3,4})(?![가-힣])",
        # 홍길동 사무5급, 홍길동(사무 6급)
        r"(?<![가-힣])([가-힣]{3,4})[\s,/(\[]*" + 직급양식,
        # 과장 홍길동, 주무관 홍길동 (직위가 이름 앞에 오는 경우)
        r"(?<![가-힣])(?:" + 직위 + r")\s*[:/]?\s*([가-힣]{3,4})(?![가-힣])",
        # 홍길동(과장), 홍길동(안전팀 과장)
        r"(?<![가-힣])([가-힣]{3,4})\s*[(\[][^)\]]{0,15}(?:" + 직위 + r")\s*[)\]]",
    ]
    for 양식 in 양식들:
        for 찾음 in re.finditer(양식, 글):
            if 이름같음(찾음.group(1)):
                후보.add(찾음.group(1))
    # 표의 칸이나 한 줄에 이름만 있는 경우
    for 줄 in 글.splitlines():
        for 칸 in 줄.split("\t"):
            칸 = 칸.strip()
            if 이름같음(칸):
                후보.add(칸)
    # 홍길동, 김철수, 이영희 처럼 나열된 경우
    for 찾음 in re.finditer(r"[가-힣]{3,4}(?:\s*[,·ㆍ/、]\s*[가-힣]{3,4})+", 글):
        조각들 = re.split(r"\s*[,·ㆍ/、]\s*", 찾음.group(0))
        if sum(1 for 조각 in 조각들 if 이름같음(조각)) >= 2:
            후보.update(조각 for 조각 in 조각들 if 이름같음(조각))
    return 후보


def 문장속이름(글):
    """문장 속에 조사와 함께 쓰인 이름 (예: 홍길동에게, 홍길동이)"""
    조사 = "이|가|은|는|을|를|의|에게|께서|께|와|과|도|만|에|이다|이며|이고|이나|으로|로"
    단어들 = set()
    for 찾음 in re.finditer(r"(?<![가-힣])([가-힣]{3})(?=(?:" + 조사 + r")(?![가-힣]))", 글):
        if 이름같음(찾음.group(1)):
            단어들.add(찾음.group(1))
    # 이름은 자주 반복되지 않으므로 전체 5회 이하로 나오는 단어만 이름으로 봄
    결과 = set()
    for 단어 in 단어들:
        if len(re.findall(r"(?<![가-힣])" + 단어, 글)) <= 5:
            결과.add(단어)
    return 결과


def 번호범위아니면(찾음):
    """1001-1012 처럼 번호 범위로 보이면 그대로 두고, 아니면 전화번호로 가린다."""
    앞, 뒤 = 찾음.group(0).split("-")
    if len(앞) == 4 and 0 < int(뒤) - int(앞) < 1000:
        return 찾음.group(0)
    return 전화가림


def 규칙만들기():
    return [
        ("주민번호", re.compile(r"\d{6}\s?-\s?[1-4]\d{6}"), "000000-0000000"),
        ("이메일", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+"), "○○@○○"),
        ("전화번호", re.compile(
            r"(?<![\d-])(?:\+82[ \t-]*)?\(?0?\d{1,2}\)?[ \t]*[-.)][ \t]*\d{3,4}[ \t]*[-.][ \t]*\d{4}(?![\d-])"
            r"|(?<![\d-])0\d{1,2}[ \t]\d{3,4}[ \t]\d{4}(?![\d-])"
            r"|(?<![\d-])0\d{9,10}(?![\d-])"), 전화가림),
        # 엑셀에서 앞자리 0이 빠진 휴대폰 번호 (예: 1012345678)
        ("전화번호", re.compile(r"(?<![\d.-])1[016-9]\d{7,8}(?![\d.-])"), 전화가림),
        # 지역번호 없는 번호 (예: 123-4567, 1234-5678) - 연도(2023-2024), 문서번호는 제외
        ("전화번호", re.compile(
            r"(?<![\d\-제호,.])(?!\d{4}-(?:19|20)\d\d(?!\d))\d{3,4}-\d{4}"
            r"(?:(?![\d\-가-힣])|(?=로|으로|번|에|이|가|은|는|을|를|와|과|입))"), 번호범위아니면),
        # 전화·연락처·Tel·HP 뒤의 번호
        ("전화번호", re.compile(
            r"((?:전화|연락처|휴대폰|핸드폰|휴대전화|팩스|Tel|TEL|tel|HP|H\.P|Fax|FAX|Mobile)\s*[.:)]?\s*)"
            r"[\d][\d \t\-.)]{2,14}\d"), r"\g<1>" + 전화가림),
        ("내선번호", re.compile(r"(내선|☎)\s*:?\s*\d{3,5}"), r"\1 0000"),
        ("이름(항목명 뒤)", re.compile(
            r"((?:성\s?명|이\s?름|작성자|담당자|검토자|승인자|입회자|확인자|점검자|결재|대상자|근무자|작업자)\s*[:：]\s*)([가-힣]{2,4})(?![가-힣])"),
            lambda m: m.group(0) if m.group(2) in 직위목록 else m.group(1) + 가림문자),
    ]


def 가리기(글, 명단, 이름들, 규칙, 집계, 직위방식="가리지 않음"):
    for 단어 in 명단:
        개수 = 글.count(단어)
        if 개수:
            글 = 글.replace(단어, 가림문자)
            집계["명단"] = 집계.get("명단", 0) + 개수
    if 이름들:
        글, 개수 = 이름정규식(이름들).subn(가림문자, 글)
        if 개수:
            집계["이름"] = 개수
    for 이름, 패턴, 바꿀말 in 규칙:
        글, 개수 = 패턴.subn(바꿀말, 글)
        if 개수:
            집계[이름] = 집계.get(이름, 0) + 개수
    return 직위가리기(글, 직위방식)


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
            if 값 and len(값) <= 10 and any(제목 in 값 for 제목 in 이름열제목):
                가릴열.add((열, 행번호))
    결과 = []
    for 행번호, 행 in enumerate(표):
        새행 = list(행)
        for 열, 제목행 in 가릴열:
            if 행번호 > 제목행 and 열 < len(새행) and str(새행[열]).strip():
                값 = str(새행[열]).strip()
                if re.fullmatch(r"[가-힣]{2,4}", 값) and 값 not in 이름제외:
                    표이름.add(값)
                else:  # 예: '사무6급 홍길동' 처럼 직급과 함께 적힌 경우
                    표이름.update(이름수집(값))
                    표이름.update(조각 for 조각 in re.split(r"[\s,/()]+", 값) if 이름같음(조각))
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


# ───────── 파워포인트(.pptx, .ppt) ─────────
def pptx읽기(경로):
    if not zipfile.is_zipfile(경로):
        raise ValueError("암호가 설정된 파일이거나 파워포인트 형식이 아닙니다.")
    결과 = []
    with zipfile.ZipFile(경로) as z:
        이름들 = z.namelist()

        def 번호순(앞):
            목록 = [n for n in 이름들 if re.fullmatch(앞 + r"\d+\.xml", n)]
            return sorted(목록, key=lambda n: int(re.findall(r"(\d+)\.xml", n)[0]))

        for 슬라이드 in 번호순("ppt/slides/slide"):
            번호 = re.findall(r"(\d+)\.xml", 슬라이드)[0]
            결과.append(f"[슬라이드 {번호}]")
            결과 += xml문단(z.read(슬라이드), "p", "t")
            메모 = f"ppt/notesSlides/notesSlide{번호}.xml"
            if 메모 in 이름들:
                메모글 = [줄 for 줄 in xml문단(z.read(메모), "p", "t") if not 줄.strip().isdigit()]
                if 메모글:
                    결과.append("(메모) " + " ".join(메모글))
            결과.append("")
    return "\n".join(결과)


def ppt읽기(경로):
    import olefile
    if not olefile.isOleFile(경로):
        raise ValueError("파워포인트 형식이 아닙니다.")
    ole = olefile.OleFileIO(경로)
    try:
        if not ole.exists("PowerPoint Document"):
            raise ValueError("파워포인트 문서 내용을 찾을 수 없습니다.")
        자료 = ole.openstream("PowerPoint Document").read()
    finally:
        ole.close()
    결과 = []
    묶음 = []  # 현재 들어가 있는 묶음 레코드 (종류, 끝위치)
    i = 0
    while i + 8 <= len(자료):
        while 묶음 and i >= 묶음[-1][1]:
            묶음.pop()
        버전, 종류, 길이 = struct.unpack_from("<HHI", 자료, i)
        if 버전 & 0xF == 0xF:  # 묶음 레코드는 안으로 들어감
            묶음.append((종류, i + 8 + 길이))
            i += 8
            continue
        # 슬라이드 마스터(0x03F8), 유인물(0x0FC9)의 서식 글자는 제외
        if not any(t in (0x03F8, 0x0FC9) for t, _ in 묶음):
            내용 = 자료[i + 8:i + 8 + 길이]
            if 종류 == 0x0FA0:  # 유니코드 글자
                결과.append(내용.decode("utf-16-le", errors="ignore"))
            elif 종류 == 0x0FA8:  # 영문 글자
                결과.append(내용.decode("latin-1", errors="ignore"))
        i += 8 + 길이
    결과 = [줄.replace("\r", "\n").replace("\x0b", "\n") for 줄 in 결과]
    return "\n".join(줄 for 줄 in 결과 if 줄.strip() and 줄.strip() != "*")


# ───────── 옛 워드(.doc) ─────────
def doc읽기(경로):
    import olefile
    if not olefile.isOleFile(경로):
        raise ValueError("워드 문서 형식이 아닙니다.")
    ole = olefile.OleFileIO(경로)
    try:
        본문 = ole.openstream("WordDocument").read()
        표시 = struct.unpack_from("<H", 본문, 0x0A)[0]
        if 표시 & 0x0100:
            raise ValueError("암호가 설정된 문서입니다. 암호 해제 후 다시 저장하십시오.")
        표이름_ = "1Table" if 표시 & 0x0200 else "0Table"
        표자료 = ole.openstream(표이름_).read()
    finally:
        ole.close()
    fcClx, lcbClx = struct.unpack_from("<II", 본문, 0x01A2)
    clx = 표자료[fcClx:fcClx + lcbClx]
    j = 0
    while j < len(clx) and clx[j] == 0x01:  # 서식 정보는 건너뜀
        j += 3 + struct.unpack_from("<H", clx, j + 1)[0]
    if j >= len(clx) or clx[j] != 0x02:
        raise ValueError("문서 구조를 읽을 수 없습니다.")
    크기 = struct.unpack_from("<I", clx, j + 1)[0]
    plc = clx[j + 5:j + 5 + 크기]
    개수 = (크기 - 4) // 12
    위치들 = struct.unpack_from(f"<{개수 + 1}I", plc, 0)
    조각들 = []
    for k in range(개수):
        fc = struct.unpack_from("<I", plc, (개수 + 1) * 4 + k * 8 + 2)[0]
        글자수 = 위치들[k + 1] - 위치들[k]
        if fc & 0x40000000:
            시작 = (fc & ~0x40000000) // 2
            조각들.append(본문[시작:시작 + 글자수].decode("cp1252", errors="ignore"))
        else:
            조각들.append(본문[fc:fc + 글자수 * 2].decode("utf-16-le", errors="ignore"))
    글 = "".join(조각들)
    글 = re.sub(r"\x13[^\x13\x14\x15]*\x14", "", 글)  # 필드 명령어 제거
    글 = re.sub(r"\x13[^\x13\x14\x15]*\x15", "", 글)
    글 = 글.replace("\r", "\n").replace("\x07", "\t").replace("\x0b", "\n")
    글 = re.sub(r"[\x00-\x08\x0c\x0e-\x1f]", "", 글)
    return 글


def 파일읽기(경로):
    확장자 = os.path.splitext(경로)[1].lower()
    읽기함수 = {
        ".pptx": pptx읽기,
        ".ppt": ppt읽기,
        ".doc": doc읽기,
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

    # 1단계 : 모든 파일을 읽고 이름을 모은다 (한 파일에서 찾은 이름은 모든 파일에서 가림)
    읽은글 = []
    for 파일 in 파일들:
        경로 = os.path.join(입력폴더, 파일)
        if not os.path.isfile(경로) or 파일.startswith("~$"):
            continue
        확장자 = os.path.splitext(파일)[1].lower()
        try:
            글 = 파일읽기(경로)
        except Exception as 오류:
            print(f"[오류] {파일} : {오류}")
            continue
        if 글 is None:
            print(f"[제외] {파일} : 지원하지 않는 형식입니다. (한글, 워드, 엑셀, PDF, 메모장만 가능)")
            continue
        읽은글.append((파일, 글))

    이름들 = set(표이름)
    for _, 글 in 읽은글:
        이름들 |= 이름수집(글)
    전체글 = "\n".join(글 for _, 글 in 읽은글)
    추정이름 = 문장속이름(전체글) - 이름들
    이름들 |= 추정이름

    # 2단계 : 가림 처리 후 저장
    for 파일, 글 in 읽은글:
        집계 = {}
        결과글 = 가리기(글, 명단, 이름들, 규칙, 집계)
        저장이름 = os.path.splitext(파일)[0] + "_가림.txt"
        with open(os.path.join(결과폴더, 저장이름), "w", encoding="utf-8") as f:
            f.write(결과글)

        내역 = ", ".join(f"{k} {v}건" for k, v in 집계.items()) or "가림 대상 없음"
        print(f"[완료] {파일} → 결과\\{저장이름}")
        print(f"        ({내역})")

    # 확인용 목록 (실제 이름이 들어 있으므로 업로드 금지)
    with open(os.path.join(기준폴더, "가림목록.txt"), "w", encoding="utf-8") as f:
        f.write("※ 이 파일에는 실제 이름이 들어 있으므로 외부에 올리지 마십시오.\n\n")
        f.write("이름이 아닌 단어가 가려진 경우 명단.txt 에 '!단어' 형식으로 적으면 다음부터 가리지 않음\n")
        f.write("(예: !구성원)\n\n")
        f.write("1. 직위·항목명·표 등으로 찾은 이름\n")
        for 이름 in sorted(이름들 - 추정이름):
            f.write(f"   {이름}\n")
        f.write("\n2. 문장 속에서 추정한 이름 (이름이 아닌 단어가 섞일 수 있으므로 확인 필요)\n")
        for 이름 in sorted(추정이름):
            f.write(f"   {이름}\n")

    print("=" * 50)
    print(f" 자동으로 가린 이름 : {len(이름들)}개 (문장 속 추정 {len(추정이름)}개 포함)")
    print(" → mask 폴더의 '가림목록.txt' 를 열어 이름이 아닌 단어가 없는지 확인하십시오.")
    print(" 처리 완료. '결과' 폴더의 파일을 열어 남은 개인정보가 없는지 반드시 확인하십시오.")
    print("=" * 50)


if __name__ == "__main__":
    try:
        main()
    except Exception as 오류:
        print("실행 중 오류가 발생했습니다:", 오류)
        sys.exit(1)
