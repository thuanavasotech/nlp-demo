"""Generate a small, believable, synthetic Vietnamese legal corpus + curated queries.

Fully offline and deterministic (seeded). No external model needed.

Outputs (committed):
  - corpus.json        ~300 docs: {id, court, level, date, charge, summary, full_text}
  - demo_queries.json  ~10 curated pairs: {query, relevant_ids, note}

Design intent for the demo:
  * 10 "anchor" judgments are hand-crafted. Each uses FORMAL legal phrasing that
    deliberately avoids the colloquial words a normal person types. The matching
    curated query is plain language. So BM25/keyword misses (few shared tokens)
    while the bi-encoder ranks the anchor near the top. That contrast is the payload.
  * ~290 "filler" judgments are template-generated across many charge types to act
    as realistic noise — including siblings in the same category, and docs that
    share surface keywords with the queries (keyword false-positives).

Run:  python generate.py
"""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
N_TARGET = 600

DATA_DIR = Path(__file__).resolve().parent
CORPUS_PATH = DATA_DIR / "corpus.json"
DEMO_QUERIES_PATH = DATA_DIR / "demo_queries.json"

rng = random.Random(SEED)


# --------------------------------------------------------------------------- #
# Shared pools
# --------------------------------------------------------------------------- #

PROVINCES = [
    "Hà Nội", "Thành phố Hồ Chí Minh", "Đà Nẵng", "Hải Phòng", "Cần Thơ",
    "Nghệ An", "Thanh Hóa", "Bình Dương", "Đồng Nai", "Khánh Hòa",
    "Lâm Đồng", "Quảng Ninh", "Bắc Ninh", "Thái Nguyên", "Long An",
    "Tiền Giang", "An Giang", "Gia Lai", "Đắk Lắk", "Bình Định",
]
DISTRICTS = [
    "Hoàn Kiếm", "Cầu Giấy", "Thủ Đức", "Bình Thạnh", "Ninh Kiều",
    "Lê Chân", "Hải Châu", "Vinh", "Sầm Sơn", "Dĩ An",
    "Biên Hòa", "Nha Trang", "Đà Lạt", "Hạ Long", "Từ Sơn",
]
LEVELS = ["sơ thẩm", "phúc thẩm"]

SURNAMES = ["Nguyễn", "Trần", "Lê", "Phạm", "Hoàng", "Huỳnh", "Phan",
            "Vũ", "Võ", "Đặng", "Bùi", "Đỗ", "Hồ", "Ngô", "Dương", "Lý"]
MIDDLE_M = ["Văn", "Hữu", "Đức", "Quang", "Minh", "Thành", "Công", "Bá"]
MIDDLE_F = ["Thị", "Thu", "Ngọc", "Thanh", "Kim", "Phương", "Hồng"]
GIVEN_M = ["An", "Bình", "Cường", "Dũng", "Hải", "Hùng", "Khoa", "Long",
           "Nam", "Phong", "Quân", "Sơn", "Tâm", "Trung", "Tuấn", "Việt"]
GIVEN_F = ["Anh", "Châu", "Dung", "Hà", "Hằng", "Hoa", "Lan", "Linh",
           "Mai", "Nga", "Nhung", "Oanh", "Thảo", "Trang", "Vân", "Yến"]


def full_name(gender: str | None = None) -> str:
    g = gender or rng.choice(["m", "f"])
    if g == "m":
        return f"{rng.choice(SURNAMES)} {rng.choice(MIDDLE_M)} {rng.choice(GIVEN_M)}"
    return f"{rng.choice(SURNAMES)} {rng.choice(MIDDLE_F)} {rng.choice(GIVEN_F)}"


def anon(name: str) -> str:
    """Initials-style anonymization as in published VN judgments (e.g. 'Nguyễn Văn A')."""
    parts = name.split()
    return " ".join(parts[:-1]) + " " + parts[-1][0]


def rand_date() -> str:
    start = date(2018, 1, 1)
    d = start + timedelta(days=rng.randint(0, 365 * 6))
    return d.isoformat()


def money() -> str:
    millions = rng.choice([5, 8, 12, 15, 20, 30, 45, 60, 80, 120, 150, 200, 300, 500])
    return f"{millions} triệu đồng"


def case_no(kind: str, level: str, year: int) -> str:
    n = rng.randint(3, 280)
    suffix = "ST" if level == "sơ thẩm" else "PT"
    return f"{n}/{year}/{kind}-{suffix}"


def court_name(level: str) -> str:
    if level == "phúc thẩm" or rng.random() < 0.35:
        return f"Tòa án nhân dân tỉnh {rng.choice(PROVINCES)}"
    return f"Tòa án nhân dân huyện {rng.choice(DISTRICTS)}, tỉnh {rng.choice(PROVINCES)}"


def assemble(court: str, no: str, d: str, charge: str,
             facts: str, reasoning: str, decision: str) -> str:
    return (
        f"{court.upper()}\n"
        f"BẢN ÁN SỐ: {no}\n"
        f"Ngày: {d}\n"
        f"V/v: {charge}\n\n"
        f"NỘI DUNG VỤ ÁN:\n{facts}\n\n"
        f"NHẬN ĐỊNH CỦA TÒA ÁN:\n{reasoning}\n\n"
        f"QUYẾT ĐỊNH:\n{decision}"
    )


# --------------------------------------------------------------------------- #
# Filler charge catalog: template fragments per charge type.
# Each template gets random parties/amounts/goods so wording varies across docs.
# --------------------------------------------------------------------------- #

GOODS = ["lô hàng nông sản", "thiết bị điện tử", "vật liệu xây dựng",
         "máy móc công nghiệp", "hàng may mặc", "linh kiện ô tô", "đồ gia dụng"]

CHARGES = [
    {
        "charge": "Trộm cắp tài sản", "kind": "HS",
        "facts": [
            "Bị cáo {a} đã lén lút lấy đi tài sản của anh/chị {b} gồm tiền và "
            "đồ vật trị giá {m} rồi tẩu thoát, sau đó bị bắt giữ.",
            "Lợi dụng sơ hở của chủ nhà, {a} đột nhập lấy tài sản trị giá {m} "
            "của gia đình {b}.",
        ],
        "reasoning": [
            "Hành vi của bị cáo đủ yếu tố cấu thành tội Trộm cắp tài sản theo Bộ "
            "luật Hình sự; bị cáo thành khẩn khai báo.",
        ],
        "decision": ["Tuyên bố bị cáo {a} phạm tội Trộm cắp tài sản, xử phạt tù có thời hạn."],
        "summary": "Bị cáo lén lút chiếm đoạt tài sản trị giá {m} của người khác.",
    },
    {
        "charge": "Cố ý gây thương tích", "kind": "HS",
        "facts": [
            "Do mâu thuẫn cá nhân, bị cáo {a} dùng hung khí đánh anh {b} gây "
            "thương tích với tỷ lệ tổn thương cơ thể được giám định.",
        ],
        "reasoning": ["Hành vi của bị cáo xâm phạm sức khỏe người khác, đủ yếu tố cấu thành tội phạm."],
        "decision": ["Tuyên bố bị cáo {a} phạm tội Cố ý gây thương tích, buộc bồi thường chi phí điều trị."],
        "summary": "Bị cáo dùng hung khí gây thương tích cho người khác do mâu thuẫn.",
    },
    {
        "charge": "Tàng trữ trái phép chất ma túy", "kind": "HS",
        "facts": ["Qua kiểm tra, lực lượng chức năng phát hiện {a} cất giấu trái phép chất ma túy."],
        "reasoning": ["Hành vi tàng trữ trái phép chất ma túy đã đủ yếu tố cấu thành tội phạm."],
        "decision": ["Tuyên bố bị cáo {a} phạm tội Tàng trữ trái phép chất ma túy."],
        "summary": "Bị cáo cất giấu trái phép chất ma túy, bị phát hiện khi kiểm tra.",
    },
    {
        "charge": "Tranh chấp hợp đồng mua bán hàng hóa", "kind": "KDTM",
        "facts": [
            "Nguyên đơn {a} và bị đơn {b} ký hợp đồng mua bán {g}. Bên mua đã "
            "thanh toán {m} nhưng cho rằng hàng giao thiếu so với thỏa thuận.",
            "Hai bên phát sinh tranh chấp về chất lượng {g} trị giá {m} đã giao theo hợp đồng.",
        ],
        "reasoning": ["Căn cứ hợp đồng và chứng cứ giao nhận, Tòa xác định nghĩa vụ của các bên."],
        "decision": ["Buộc bị đơn {b} thực hiện nghĩa vụ thanh toán/giao hàng theo hợp đồng."],
        "summary": "Tranh chấp về số lượng/chất lượng {g} theo hợp đồng mua bán trị giá {m}.",
    },
    {
        "charge": "Tranh chấp hợp đồng vay tài sản", "kind": "DS",
        "facts": [
            "Nguyên đơn {a} cho bị đơn {b} vay {m} có giấy biên nhận. Đến hạn, bị "
            "đơn mới trả một phần và còn nợ lại khoản tiền vay.",
            "Bị đơn {b} thừa nhận có vay {m} của nguyên đơn {a} nhưng chưa trả hết nợ gốc và lãi.",
        ],
        "reasoning": ["Giao dịch vay tài sản hợp pháp; bị đơn có nghĩa vụ trả nợ gốc và lãi theo thỏa thuận."],
        "decision": ["Buộc bị đơn {b} trả cho nguyên đơn {a} khoản tiền vay còn lại."],
        "summary": "Nguyên đơn đòi bị đơn trả nợ khoản vay {m} đã quá hạn.",
    },
    {
        "charge": "Tranh chấp quyền sử dụng đất", "kind": "DS",
        "facts": ["Nguyên đơn {a} và bị đơn {b} tranh chấp quyền sử dụng thửa đất có giấy chứng nhận."],
        "reasoning": ["Căn cứ hồ sơ địa chính và nguồn gốc sử dụng, Tòa xác định quyền sử dụng đất hợp pháp."],
        "decision": ["Công nhận quyền sử dụng đất hợp pháp cho đương sự theo quy định."],
        "summary": "Tranh chấp quyền sử dụng đất giữa hai bên đương sự.",
    },
    {
        "charge": "Ly hôn", "kind": "HNGĐ",
        "facts": ["Nguyên đơn {a} xin ly hôn với {b} do mâu thuẫn vợ chồng kéo dài, không còn chung sống."],
        "reasoning": ["Quan hệ hôn nhân không còn duy trì được mục đích; có căn cứ giải quyết cho ly hôn."],
        "decision": ["Công nhận thuận tình/cho ly hôn; giải quyết con chung và tài sản theo quy định."],
        "summary": "Vợ chồng mâu thuẫn kéo dài, yêu cầu Tòa giải quyết ly hôn.",
    },
    {
        "charge": "Tranh chấp hợp đồng lao động", "kind": "LĐ",
        "facts": ["Nguyên đơn {a} khởi kiện đơn vị {b} liên quan đến việc thực hiện hợp đồng lao động."],
        "reasoning": ["Căn cứ hợp đồng lao động và quy định pháp luật lao động, Tòa xác định quyền và nghĩa vụ các bên."],
        "decision": ["Buộc các bên thực hiện nghĩa vụ theo hợp đồng lao động và quy định pháp luật."],
        "summary": "Tranh chấp giữa người lao động và đơn vị sử dụng lao động.",
    },
    {
        "charge": "Tranh chấp hợp đồng thuê nhà", "kind": "DS",
        "facts": ["Nguyên đơn {a} và bị đơn {b} phát sinh tranh chấp về việc thực hiện hợp đồng thuê nhà ở."],
        "reasoning": ["Căn cứ hợp đồng thuê và thực tế sử dụng, Tòa xác định nghĩa vụ của các bên."],
        "decision": ["Buộc các bên thực hiện nghĩa vụ theo hợp đồng thuê nhà."],
        "summary": "Tranh chấp về quyền và nghĩa vụ trong hợp đồng thuê nhà.",
    },
    {
        "charge": "Lừa đảo chiếm đoạt tài sản", "kind": "HS",
        "facts": ["Bị cáo {a} đưa ra thông tin không đúng sự thật để anh/chị {b} tin tưởng giao {m}, rồi chiếm đoạt."],
        "reasoning": ["Hành vi gian dối nhằm chiếm đoạt tài sản đủ yếu tố cấu thành tội Lừa đảo chiếm đoạt tài sản."],
        "decision": ["Tuyên bố bị cáo {a} phạm tội Lừa đảo chiếm đoạt tài sản, buộc trả lại tài sản đã chiếm đoạt."],
        "summary": "Bị cáo dùng thủ đoạn gian dối chiếm đoạt {m} của bị hại.",
    },
    {
        "charge": "Vi phạm quy định về tham gia giao thông đường bộ", "kind": "HS",
        "facts": ["Bị cáo {a} điều khiển phương tiện không tuân thủ quy tắc giao thông, gây tai nạn làm người khác bị thương."],
        "reasoning": ["Hành vi vi phạm quy định giao thông là nguyên nhân trực tiếp gây hậu quả, đủ yếu tố cấu thành tội phạm."],
        "decision": ["Tuyên bố bị cáo {a} phạm tội, buộc bồi thường thiệt hại cho người bị hại."],
        "summary": "Bị cáo vi phạm quy tắc giao thông gây tai nạn, làm người khác bị thương.",
    },
    {
        "charge": "Tranh chấp bồi thường thiệt hại ngoài hợp đồng", "kind": "DS",
        "facts": [
            "Nguyên đơn {a} yêu cầu bị đơn {b} bồi thường thiệt hại trị giá {m} do hành vi gây thiệt hại.",
            "Do bị đơn {b} có hành vi gây thiệt hại đến tài sản, nguyên đơn {a} khởi kiện yêu cầu bồi thường {m}.",
        ],
        "reasoning": ["Có căn cứ xác định thiệt hại thực tế và mối quan hệ nhân quả; phát sinh trách nhiệm bồi thường."],
        "decision": ["Buộc bị đơn {b} bồi thường cho nguyên đơn {a} phần thiệt hại đã được xác định."],
        "summary": "Yêu cầu bồi thường thiệt hại ngoài hợp đồng trị giá {m}.",
    },
    {
        "charge": "Tranh chấp thừa kế tài sản", "kind": "DS",
        "facts": [
            "Người để lại di sản qua đời, các đồng thừa kế là {a} và {b} không thống nhất "
            "được việc phân chia khối di sản gồm nhà đất và tài sản khác.",
            "Sau khi cha mẹ qua đời không để lại di chúc, các con là {a} và {b} tranh chấp "
            "về việc chia di sản thừa kế theo pháp luật.",
        ],
        "reasoning": ["Tòa xác định hàng thừa kế, kỷ phần của mỗi người và phương án phân chia di sản phù hợp quy định."],
        "decision": ["Chia di sản thừa kế cho các đồng thừa kế theo kỷ phần được xác định."],
        "summary": "Tranh chấp phân chia di sản thừa kế giữa các đồng thừa kế.",
    },
    {
        "charge": "Tranh chấp hợp đồng tín dụng", "kind": "KDTM",
        "facts": [
            "Tổ chức tín dụng khởi kiện khách hàng {b} do vi phạm nghĩa vụ trả nợ theo hợp "
            "đồng tín dụng, dư nợ gốc và lãi là {m}, có tài sản bảo đảm.",
            "Bên vay {b} không thanh toán đúng hạn khoản vay {m} theo hợp đồng tín dụng, "
            "ngân hàng yêu cầu xử lý tài sản thế chấp để thu hồi nợ.",
        ],
        "reasoning": ["Hợp đồng tín dụng và hợp đồng bảo đảm hợp pháp; phát sinh nghĩa vụ trả nợ và quyền xử lý tài sản bảo đảm."],
        "decision": ["Buộc bên vay {b} thanh toán nợ gốc và lãi; được xử lý tài sản bảo đảm nếu không trả nợ."],
        "summary": "Tranh chấp nghĩa vụ trả nợ {m} theo hợp đồng tín dụng có tài sản bảo đảm.",
    },
    {
        "charge": "Khiếu kiện quyết định hành chính", "kind": "HC",
        "facts": [
            "Người khởi kiện {a} không đồng ý với quyết định hành chính của cơ quan nhà nước "
            "về việc xử phạt vi phạm hành chính, cho rằng quyết định không đúng quy định.",
            "Người khởi kiện {a} yêu cầu hủy quyết định hành chính liên quan đến quản lý đất đai "
            "vì cho rằng trình tự, thủ tục ban hành không bảo đảm.",
        ],
        "reasoning": ["Tòa xem xét tính hợp pháp của quyết định hành chính về thẩm quyền, trình tự, thủ tục và nội dung."],
        "decision": ["Chấp nhận một phần yêu cầu khởi kiện; xem xét tính hợp pháp của quyết định hành chính bị kiện."],
        "summary": "Khiếu kiện yêu cầu xem xét tính hợp pháp của một quyết định hành chính.",
    },
    {
        "charge": "Tổ chức đánh bạc", "kind": "HS",
        "facts": ["Bị cáo {a} tổ chức cho nhiều người tham gia đánh bạc được thua bằng tiền, bị phát hiện và bắt giữ."],
        "reasoning": ["Hành vi của bị cáo đủ yếu tố cấu thành tội phạm về đánh bạc theo quy định pháp luật hình sự."],
        "decision": ["Tuyên bố bị cáo {a} phạm tội, áp dụng hình phạt theo quy định."],
        "summary": "Bị cáo tổ chức cho nhiều người đánh bạc được thua bằng tiền.",
    },
    {
        "charge": "Tranh chấp hợp đồng đặt cọc", "kind": "DS",
        "facts": ["Các bên {a} và {b} ký thỏa thuận đặt cọc {m} để bảo đảm giao kết hợp đồng, sau đó phát sinh tranh chấp về việc thực hiện."],
        "reasoning": ["Căn cứ thỏa thuận đặt cọc, Tòa xác định trách nhiệm của bên vi phạm về khoản tiền cọc và phạt cọc."],
        "decision": ["Giải quyết hậu quả của việc đặt cọc theo thỏa thuận và quy định pháp luật."],
        "summary": "Tranh chấp về khoản đặt cọc {m} bảo đảm giao kết hợp đồng.",
    },
]


def make_filler(idx: int) -> dict:
    spec = rng.choice(CHARGES)
    level = rng.choice(LEVELS)
    court = court_name(level)
    d = rand_date()
    no = case_no(spec["kind"], level, int(d[:4]))
    a, b = full_name(), full_name()
    slots = {"a": anon(a), "b": anon(b), "m": money(), "g": rng.choice(GOODS)}

    facts = rng.choice(spec["facts"]).format(**slots)
    reasoning = rng.choice(spec["reasoning"]).format(**slots)
    decision = rng.choice(spec["decision"]).format(**slots)
    summary = spec["summary"].format(**slots)

    return {
        "id": f"VA-{idx:04d}",
        "court": court,
        "level": level,
        "date": d,
        "charge": spec["charge"],
        "summary": summary,
        "full_text": assemble(court, no, d, spec["charge"], facts, reasoning, decision),
    }


# --------------------------------------------------------------------------- #
# Anchors: hand-crafted. Formal wording that AVOIDS the colloquial query words.
# Each ties to one curated query; keyword misses, semantic should win.
# --------------------------------------------------------------------------- #

ANCHORS = [
    {
        "id": "AN-001",
        "charge": "Tranh chấp hợp đồng mua bán hàng hóa",
        "level": "sơ thẩm",
        "summary": "Bên bán chậm bàn giao hàng hóa, viện dẫn sự kiện bất khả kháng để được miễn trừ trách nhiệm.",
        "facts": (
            "Theo hợp đồng, bên cung cấp có nghĩa vụ bàn giao hàng đúng thời điểm "
            "thỏa thuận. Tuy nhiên việc bàn giao bị chậm trễ. Bên cung cấp trình bày "
            "nguyên nhân là do mưa lũ kéo dài làm gián đoạn vận chuyển, đề nghị được "
            "miễn trừ trách nhiệm vì đây là sự kiện bất khả kháng nằm ngoài khả năng "
            "kiểm soát."
        ),
        "reasoning": (
            "Tòa xét điều kiện của một sự kiện bất khả kháng: xảy ra khách quan, "
            "không thể lường trước và không thể khắc phục dù đã áp dụng mọi biện pháp "
            "cần thiết. Trên cơ sở đó xác định phạm vi được miễn trừ nghĩa vụ."
        ),
        "decision": (
            "Chấp nhận một phần yêu cầu; xác định bên cung cấp được miễn trừ trách "
            "nhiệm tương ứng với khoảng thời gian xảy ra sự kiện bất khả kháng."
        ),
        "query": "người bán giao hàng muộn rồi nói tại thiên tai nên không chịu phạt",
        "note": "Query dùng 'thiên tai/không chịu phạt'; văn bản dùng 'sự kiện bất khả kháng/miễn trừ trách nhiệm'. Ít từ trùng nên keyword trượt, ngữ nghĩa khớp.",
    },
    {
        "id": "AN-002",
        "charge": "Tranh chấp hợp đồng vay tài sản",
        "level": "sơ thẩm",
        "summary": "Bị đơn không thực hiện nghĩa vụ hoàn trả khoản vay và đã rời khỏi nơi cư trú.",
        "facts": (
            "Các bên xác lập giao dịch vay tài sản có giấy biên nhận. Khi đến thời "
            "hạn, bên có nghĩa vụ không thực hiện việc hoàn trả. Quá trình giải quyết, "
            "đương sự đã rời khỏi nơi cư trú, không xác định được địa chỉ liên hệ, phải "
            "niêm yết công khai văn bản tố tụng."
        ),
        "reasoning": (
            "Giao dịch hợp pháp, phát sinh nghĩa vụ hoàn trả. Việc đương sự vắng mặt "
            "không cản trở Tòa giải quyết vụ án theo thủ tục chung."
        ),
        "decision": "Buộc bên có nghĩa vụ hoàn trả toàn bộ khoản tiền vay cùng tiền lãi theo quy định.",
        "query": "vay tiền lâu không trả còn trốn đi nơi khác sống",
        "note": "Query 'trốn đi/không trả'; văn bản 'rời khỏi nơi cư trú/không thực hiện nghĩa vụ hoàn trả'. Keyword yếu, ngữ nghĩa khớp.",
    },
    {
        "id": "AN-003",
        "charge": "Tranh chấp quyền sử dụng đất",
        "level": "sơ thẩm",
        "summary": "Bị đơn xây dựng công trình vượt mốc giới, lấn sang thửa đất liền kề của nguyên đơn.",
        "facts": (
            "Hai thửa đất liền kề có ranh giới đã được thể hiện trên hồ sơ địa chính. "
            "Trong quá trình xây dựng, công trình của một bên đã vượt quá mốc giới, "
            "chiếm dụng một phần diện tích thuộc quyền sử dụng của bên còn lại."
        ),
        "reasoning": (
            "Căn cứ kết quả đo đạc, thẩm định tại chỗ và hồ sơ địa chính, Tòa xác định "
            "phần diện tích bị lấn chiếm và quyền sử dụng hợp pháp của mỗi bên."
        ),
        "decision": "Buộc bên xây dựng tháo dỡ phần công trình vượt mốc giới, trả lại diện tích đã lấn chiếm.",
        "query": "hàng xóm xây nhà lấn sang phần đất của tôi",
        "note": "Query đời thường 'hàng xóm/đất của tôi'; văn bản 'thửa đất liền kề/vượt mốc giới/lấn chiếm'. Semantic thắng.",
    },
    {
        "id": "AN-004",
        "charge": "Tranh chấp hợp đồng lao động",
        "level": "sơ thẩm",
        "summary": "Người sử dụng lao động đơn phương chấm dứt hợp đồng với lao động nữ đang trong thời kỳ thai sản.",
        "facts": (
            "Người lao động là nữ, tại thời điểm bị chấm dứt hợp đồng đang trong thời "
            "kỳ thai sản. Người sử dụng lao động đã đơn phương chấm dứt hợp đồng lao "
            "động. Người lao động khởi kiện yêu cầu nhận trở lại làm việc và bồi thường."
        ),
        "reasoning": (
            "Pháp luật lao động hạn chế việc đơn phương chấm dứt hợp đồng đối với lao "
            "động nữ trong thời kỳ mang thai, nghỉ thai sản; việc chấm dứt là trái quy định."
        ),
        "decision": "Tuyên việc đơn phương chấm dứt hợp đồng là trái pháp luật; buộc bồi thường theo quy định.",
        "query": "công ty cho nghỉ việc lúc đang mang bầu",
        "note": "Query 'cho nghỉ việc/mang bầu'; văn bản 'đơn phương chấm dứt hợp đồng/lao động nữ/thời kỳ thai sản'. Keyword trượt.",
    },
    {
        "id": "AN-005",
        "charge": "Vi phạm quy định về tham gia giao thông đường bộ",
        "level": "sơ thẩm",
        "summary": "Sau khi gây tai nạn, bị cáo rời khỏi hiện trường, không cứu giúp người bị nạn.",
        "facts": (
            "Bị cáo điều khiển phương tiện không bảo đảm khoảng cách an toàn, gây va "
            "chạm khiến một người bị thương nặng. Sau khi xảy ra va chạm, bị cáo đã "
            "rời khỏi hiện trường mà không thực hiện việc cứu giúp người bị nạn."
        ),
        "reasoning": (
            "Hành vi vi phạm là nguyên nhân trực tiếp gây hậu quả; tình tiết rời khỏi "
            "hiện trường, không cứu giúp người bị nạn là tình tiết tăng nặng."
        ),
        "decision": "Tuyên bố bị cáo phạm tội; áp dụng hình phạt tù và buộc bồi thường thiệt hại.",
        "query": "lái xe gây tai nạn xong phóng đi mất không dừng lại",
        "note": "Query 'phóng đi mất'; văn bản 'rời khỏi hiện trường/không cứu giúp người bị nạn'. Semantic khớp ý bỏ chạy.",
    },
    {
        "id": "AN-006",
        "charge": "Ly hôn",
        "level": "sơ thẩm",
        "summary": "Nguyên đơn xin ly hôn do bị bạo lực gia đình, thường xuyên bị ngược đãi.",
        "facts": (
            "Nguyên đơn trình bày trong thời gian chung sống thường xuyên bị ngược "
            "đãi, có hành vi bạo lực gia đình, đời sống chung trở nên trầm trọng, mục "
            "đích hôn nhân không đạt được."
        ),
        "reasoning": (
            "Có căn cứ xác định tình trạng hôn nhân trầm trọng, đời sống chung không "
            "thể kéo dài; yêu cầu ly hôn là có cơ sở."
        ),
        "decision": "Chấp nhận yêu cầu ly hôn; giải quyết con chung và tài sản theo quy định.",
        "query": "vợ bị chồng đánh đập nhiều lần muốn chia tay",
        "note": "Query 'đánh đập/chia tay'; văn bản 'bạo lực gia đình/ngược đãi/ly hôn'. Keyword yếu, semantic mạnh.",
    },
    {
        "id": "AN-007",
        "charge": "Tranh chấp hợp đồng mua bán hàng hóa",
        "level": "sơ thẩm",
        "summary": "Hàng giao không đúng chất lượng cam kết, là sản phẩm giả mạo nhãn hiệu, qua giao dịch điện tử.",
        "facts": (
            "Bên mua đặt mua sản phẩm thông qua giao dịch điện tử. Khi nhận, sản phẩm "
            "không đúng chất lượng cam kết trong thỏa thuận và có dấu hiệu giả mạo "
            "nhãn hiệu của nhà sản xuất, không đúng mô tả."
        ),
        "reasoning": (
            "Bên bán có nghĩa vụ giao hàng đúng chất lượng, đúng mô tả; việc giao hàng "
            "không đúng cam kết làm phát sinh trách nhiệm của bên bán."
        ),
        "decision": "Buộc bên bán hoàn trả tiền và bồi thường phần thiệt hại tương ứng.",
        "query": "mua đồ trên mạng nhận phải hàng nhái kém chất lượng",
        "note": "Query 'trên mạng/hàng nhái'; văn bản 'giao dịch điện tử/giả mạo nhãn hiệu/không đúng chất lượng cam kết'. Semantic khớp.",
    },
    {
        "id": "AN-008",
        "charge": "Lừa đảo chiếm đoạt tài sản",
        "level": "sơ thẩm",
        "summary": "Bị cáo đưa thông tin gian dối để nhận tiền đặt cọc rồi cắt liên lạc, chiếm đoạt tài sản.",
        "facts": (
            "Bị cáo đăng thông tin không đúng sự thật về việc cung cấp hàng hóa, khiến "
            "bị hại tin tưởng chuyển khoản tiền đặt cọc. Sau khi nhận tiền, bị cáo cắt "
            "đứt liên lạc và chiếm đoạt toàn bộ số tiền."
        ),
        "reasoning": (
            "Thủ đoạn gian dối có trước nhằm chiếm đoạt tài sản; hành vi đủ yếu tố cấu "
            "thành tội Lừa đảo chiếm đoạt tài sản."
        ),
        "decision": "Tuyên bố bị cáo phạm tội; buộc trả lại số tiền đã chiếm đoạt cho bị hại.",
        "query": "bị lừa chuyển tiền cọc xong họ chặn liên lạc mất hút",
        "note": "Query 'lừa/chặn liên lạc'; văn bản 'thông tin gian dối/cắt đứt liên lạc/chiếm đoạt tài sản'. Một phần trùng (đặt cọc) nhưng ngữ nghĩa rõ hơn.",
    },
    {
        "id": "AN-009",
        "charge": "Tranh chấp hợp đồng thuê nhà",
        "level": "sơ thẩm",
        "summary": "Bên cho thuê chấm dứt hợp đồng trước thời hạn, yêu cầu bên thuê bàn giao lại nhà.",
        "facts": (
            "Hợp đồng thuê nhà ở còn thời hạn. Bên cho thuê thông báo chấm dứt hợp đồng "
            "trước thời hạn và yêu cầu bên thuê bàn giao lại nhà. Bên thuê không đồng ý "
            "vì cho rằng chưa có căn cứ chấm dứt."
        ),
        "reasoning": (
            "Việc chấm dứt hợp đồng trước thời hạn phải có căn cứ theo thỏa thuận và "
            "quy định pháp luật; nếu không, bên chấm dứt phải chịu trách nhiệm."
        ),
        "decision": "Xác định việc chấm dứt hợp đồng trước thời hạn là không có căn cứ; buộc tiếp tục thực hiện hợp đồng.",
        "query": "đang thuê nhà thì chủ đòi lại sớm hơn trong hợp đồng",
        "note": "Query 'chủ đòi lại sớm'; văn bản 'bên cho thuê chấm dứt hợp đồng trước thời hạn/bàn giao lại nhà'. Semantic khớp.",
    },
    {
        "id": "AN-010",
        "charge": "Tranh chấp hợp đồng lao động",
        "level": "sơ thẩm",
        "summary": "Người sử dụng lao động chậm chi trả tiền lương nhiều kỳ cho người lao động.",
        "facts": (
            "Người lao động làm việc theo hợp đồng nhưng nhiều kỳ liên tiếp không được "
            "chi trả tiền lương đúng hạn. Người lao động khởi kiện yêu cầu thanh toán "
            "tiền lương còn thiếu và tiền lãi do chậm trả."
        ),
        "reasoning": (
            "Người sử dụng lao động có nghĩa vụ trả lương đầy đủ, đúng hạn; việc chậm "
            "chi trả tiền lương nhiều kỳ là vi phạm nghĩa vụ."
        ),
        "decision": "Buộc người sử dụng lao động thanh toán tiền lương còn thiếu và tiền lãi do chậm trả.",
        "query": "đi làm mấy tháng liền không được trả lương",
        "note": "Query 'đi làm/không được trả lương'; văn bản 'chậm chi trả tiền lương nhiều kỳ'. Phần trùng (lương) nhưng anchor là bản án sát ý nhất.",
    },
    {
        "id": "AN-011",
        "charge": "Tranh chấp thừa kế tài sản",
        "kind": "DS",
        "level": "sơ thẩm",
        "summary": "Các con tranh chấp phân chia di sản là nhà đất của cha mẹ để lại khi không có di chúc.",
        "facts": (
            "Người để lại di sản qua đời mà không lập di chúc. Khối di sản gồm quyền sử "
            "dụng đất và nhà ở. Các đồng thừa kế thuộc hàng thừa kế thứ nhất không thống "
            "nhất được phương án phân chia, một bên đang trực tiếp quản lý toàn bộ di sản."
        ),
        "reasoning": (
            "Khi người chết không để lại di chúc, di sản được chia theo pháp luật cho "
            "những người thuộc hàng thừa kế, mỗi người hưởng kỷ phần bằng nhau."
        ),
        "decision": "Chia di sản thừa kế theo pháp luật; xác định kỷ phần của từng đồng thừa kế.",
        "query": "anh em tranh nhau căn nhà bố mẹ để lại mà không có giấy gì",
        "note": "Query 'tranh nhau nhà bố mẹ để lại'; văn bản 'di sản/đồng thừa kế/chia theo pháp luật'. Keyword trượt, semantic khớp.",
    },
    {
        "id": "AN-012",
        "charge": "Tranh chấp bồi thường thiệt hại ngoài hợp đồng",
        "kind": "DS",
        "level": "sơ thẩm",
        "summary": "Vật nuôi không được trông giữ gây thương tích cho người khác, phát sinh trách nhiệm bồi thường của chủ sở hữu.",
        "facts": (
            "Vật nuôi của bị đơn không được trông giữ, quản lý đã tấn công gây thương "
            "tích cho người khác, buộc người bị hại phải điều trị y tế và phát sinh chi "
            "phí. Nguyên đơn yêu cầu bồi thường chi phí điều trị và tổn thất sức khỏe."
        ),
        "reasoning": (
            "Chủ sở hữu, người chiếm hữu vật nuôi phải bồi thường thiệt hại do vật nuôi "
            "gây ra; có mối quan hệ nhân quả giữa việc buông lỏng quản lý và thiệt hại."
        ),
        "decision": "Buộc chủ sở hữu vật nuôi bồi thường chi phí điều trị và tổn thất cho người bị hại.",
        "query": "chó nhà hàng xóm thả rông cắn người phải đi viện",
        "note": "Query 'chó thả rông cắn người'; văn bản 'vật nuôi/trách nhiệm bồi thường của chủ sở hữu'. Semantic khớp ý.",
    },
    {
        "id": "AN-013",
        "charge": "Tranh chấp hợp đồng đặt cọc",
        "kind": "DS",
        "level": "sơ thẩm",
        "summary": "Bên nhận đặt cọc từ chối giao kết hợp đồng chuyển nhượng, phải chịu phạt cọc.",
        "facts": (
            "Các bên xác lập thỏa thuận đặt cọc để bảo đảm việc giao kết hợp đồng chuyển "
            "nhượng quyền sử dụng đất. Sau đó bên nhận đặt cọc thay đổi ý định, từ chối "
            "tiếp tục giao kết và không hoàn trả khoản tiền đã nhận."
        ),
        "reasoning": (
            "Khi bên nhận đặt cọc từ chối giao kết, thực hiện hợp đồng thì phải trả lại "
            "tiền cọc và một khoản tiền tương đương (phạt cọc), trừ trường hợp có thỏa thuận khác."
        ),
        "decision": "Buộc bên nhận đặt cọc hoàn trả tiền cọc và chịu phạt cọc theo quy định.",
        "query": "đặt cọc mua đất xong chủ đất đổi ý không bán nữa",
        "note": "Query 'đổi ý không bán'; văn bản 'bên nhận đặt cọc từ chối giao kết/phạt cọc'. Một phần trùng (đặt cọc) nhưng anchor sát ý nhất.",
    },
    {
        "id": "AN-014",
        "charge": "Tranh chấp hợp đồng tín dụng",
        "kind": "KDTM",
        "level": "sơ thẩm",
        "summary": "Bên vay mất khả năng thanh toán khoản vay trả góp; tổ chức tín dụng yêu cầu xử lý tài sản bảo đảm.",
        "facts": (
            "Bên vay giao kết hợp đồng tín dụng có tài sản thế chấp để mua nhà ở, trả nợ "
            "theo phương thức trả dần hàng tháng. Sau một thời gian, bên vay không còn khả "
            "năng thanh toán, phát sinh nợ quá hạn cả gốc và lãi."
        ),
        "reasoning": (
            "Hợp đồng tín dụng và hợp đồng thế chấp hợp pháp; khi bên vay vi phạm nghĩa "
            "vụ trả nợ, bên cho vay có quyền yêu cầu xử lý tài sản bảo đảm để thu hồi nợ."
        ),
        "decision": "Buộc bên vay thanh toán nợ gốc và lãi; được xử lý tài sản thế chấp nếu không trả nợ.",
        "query": "vay ngân hàng mua nhà trả góp rồi không còn tiền đóng hằng tháng",
        "note": "Query 'trả góp/không còn tiền đóng'; văn bản 'hợp đồng tín dụng/nợ quá hạn/xử lý tài sản bảo đảm'. Semantic khớp.",
    },
    {
        "id": "AN-015",
        "charge": "Khiếu kiện quyết định hành chính",
        "kind": "HC",
        "level": "sơ thẩm",
        "summary": "Người dân khởi kiện quyết định thu hồi đất vì cho rằng phương án bồi thường, hỗ trợ chưa thỏa đáng.",
        "facts": (
            "Cơ quan nhà nước ban hành quyết định thu hồi đất để thực hiện dự án và phê "
            "duyệt phương án bồi thường, hỗ trợ, tái định cư. Người sử dụng đất cho rằng "
            "đơn giá bồi thường thấp hơn giá trị thực tế và khởi kiện yêu cầu xem xét lại."
        ),
        "reasoning": (
            "Tòa xem xét tính hợp pháp của quyết định hành chính về thẩm quyền, trình tự, "
            "thủ tục và việc áp dụng chính sách bồi thường, hỗ trợ, tái định cư."
        ),
        "decision": "Xem xét tính hợp pháp của quyết định bị kiện; chấp nhận một phần yêu cầu khởi kiện.",
        "query": "bị nhà nước thu hồi đất làm dự án nhưng tiền đền bù quá thấp",
        "note": "Query 'đền bù quá thấp'; văn bản 'phương án bồi thường, hỗ trợ, tái định cư/đơn giá thấp hơn giá trị thực tế'. Một phần trùng (thu hồi đất) nhưng semantic khớp ý 'đền bù không thỏa đáng'.",
    },
    {
        "id": "AN-016",
        "charge": "Ly hôn",
        "kind": "HNGĐ",
        "level": "sơ thẩm",
        "summary": "Sau khi ly hôn, hai bên tranh chấp về việc ai được trực tiếp nuôi con dưới ba tuổi.",
        "facts": (
            "Quan hệ hôn nhân chấm dứt. Hai bên đều có nguyện vọng được trực tiếp trông "
            "nom, chăm sóc con chung còn nhỏ. Mỗi bên trình bày về điều kiện kinh tế, chỗ "
            "ở và thời gian dành cho việc nuôi dưỡng con."
        ),
        "reasoning": (
            "Việc giao con cho ai trực tiếp nuôi căn cứ vào quyền lợi mọi mặt của con; "
            "con dưới ba tuổi được giao cho mẹ trực tiếp nuôi nếu không có thỏa thuận khác."
        ),
        "decision": "Giao con chung cho một bên trực tiếp nuôi; bên còn lại cấp dưỡng và có quyền thăm nom.",
        "query": "ly hôn xong hai vợ chồng giành nhau nuôi đứa con nhỏ",
        "note": "Query 'giành nhau nuôi con'; văn bản 'trực tiếp nuôi con/quyền lợi mọi mặt của con/cấp dưỡng'. Semantic khớp.",
    },
    {
        "id": "AN-017",
        "charge": "Tranh chấp quyền sử dụng đất",
        "kind": "DS",
        "level": "sơ thẩm",
        "summary": "Phần đất bị vây bọc không có lối ra đường công cộng; chủ đất yêu cầu mở lối đi qua bất động sản liền kề.",
        "facts": (
            "Thửa đất của nguyên đơn bị các bất động sản khác vây bọc, không có hoặc không "
            "đủ lối ra đường công cộng. Chủ bất động sản liền kề không đồng ý dành lối đi, "
            "khiến việc đi lại, vận chuyển của nguyên đơn bị cản trở."
        ),
        "reasoning": (
            "Chủ sở hữu bất động sản bị vây bọc có quyền yêu cầu mở một lối đi hợp lý qua "
            "bất động sản liền kề và phải đền bù tương xứng, theo quy định về quyền về lối đi qua."
        ),
        "decision": "Buộc chủ bất động sản liền kề dành một lối đi hợp lý; xác định nghĩa vụ đền bù tương ứng.",
        "query": "hàng xóm bịt mất lối đi duy nhất ra đường của nhà tôi",
        "note": "Query 'bịt lối đi ra đường'; văn bản 'bất động sản bị vây bọc/quyền về lối đi qua'. Keyword trượt, semantic khớp.",
    },
    {
        "id": "AN-018",
        "charge": "Tranh chấp bồi thường thiệt hại ngoài hợp đồng",
        "kind": "DS",
        "level": "sơ thẩm",
        "summary": "Cơ sở kinh doanh gây tiếng ồn vượt mức vào ban đêm, ảnh hưởng sinh hoạt của hộ liền kề.",
        "facts": (
            "Cơ sở kinh doanh dịch vụ giải trí hoạt động đến khuya, phát ra âm thanh vượt "
            "quá giới hạn cho phép, gây ảnh hưởng nghiêm trọng đến sinh hoạt và nghỉ ngơi "
            "của các hộ dân liền kề. Nguyên đơn yêu cầu chấm dứt hành vi và bồi thường."
        ),
        "reasoning": (
            "Hành vi gây ô nhiễm tiếng ồn vượt quy chuẩn, ảnh hưởng đến quyền của người "
            "khác làm phát sinh nghĩa vụ chấm dứt hành vi và bồi thường thiệt hại."
        ),
        "decision": "Buộc cơ sở kinh doanh chấm dứt hành vi gây tiếng ồn vượt mức và bồi thường thiệt hại.",
        "query": "quán karaoke gần nhà mở nhạc ầm ĩ cả đêm không ngủ được",
        "note": "Query 'quán karaoke ầm ĩ cả đêm'; văn bản 'gây ô nhiễm tiếng ồn vượt quy chuẩn/chấm dứt hành vi'. Semantic khớp.",
    },
]


def _anchor_kind(spec: dict) -> str:
    if "kind" in spec:
        return spec["kind"]
    return "DS" if "Tranh chấp" in spec["charge"] else "HS"


def build_anchor(spec: dict) -> dict:
    level = spec["level"]
    court = court_name(level)
    d = rand_date()
    no = case_no(_anchor_kind(spec), level, int(d[:4]))
    return {
        "id": spec["id"],
        "court": court,
        "level": level,
        "date": d,
        "charge": spec["charge"],
        "summary": spec["summary"],
        "full_text": assemble(court, no, d, spec["charge"],
                              spec["facts"], spec["reasoning"], spec["decision"]),
    }


# --------------------------------------------------------------------------- #
# Build + write
# --------------------------------------------------------------------------- #

def main() -> None:
    corpus = [build_anchor(a) for a in ANCHORS]
    n_filler = N_TARGET - len(corpus)
    corpus += [make_filler(i + 1) for i in range(n_filler)]

    queries = [
        {"query": a["query"], "relevant_ids": [a["id"]], "note": a["note"]}
        for a in ANCHORS
    ]

    CORPUS_PATH.write_text(json.dumps(corpus, ensure_ascii=False, indent=2), encoding="utf-8")
    DEMO_QUERIES_PATH.write_text(json.dumps(queries, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Wrote {len(corpus)} docs  -> {CORPUS_PATH.name}")
    print(f"Wrote {len(queries)} curated query pairs -> {DEMO_QUERIES_PATH.name}")


if __name__ == "__main__":
    main()
