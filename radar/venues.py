"""Top-tier 학회/저널 정의와 venue 문자열 정규화.

S2/OpenAlex/Crossref는 같은 학회를 서로 다른 문자열로 준다
("NeurIPS" / "Advances in Neural Information Processing Systems" /
 "2025 IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)").
정규식으로 canonical 약어에 매핑한다.
"""

from __future__ import annotations

import re

from .common import norm_title

# canonical -> (분야, 정규식). 정규식은 norm_title()로 정규화된 문자열에 적용.
TIER1: dict[str, tuple[str, str]] = {
    # --- ML / AI 학회 ---
    "NeurIPS": ("ML", r"\b(neurips|nips)\b|neural information processing systems"),
    "ICML": ("ML", r"\bicml\b|international conference on machine learning"),
    "ICLR": ("ML", r"\biclr\b|international conference on learning representations"),
    "AAAI": ("AI", r"\baaai\b|aaai conference on artificial intelligence"),
    "IJCAI": ("AI", r"\bijcai\b|international joint conference on artificial intelligence"),
    # --- Computer Vision 학회 ---
    "CVPR": ("CV", r"\bcvpr\b|computer vision and pattern recognition"),
    "ICCV": ("CV", r"\biccv\b|international conference on computer vision"),
    "ECCV": ("CV", r"\beccv\b|european conference on computer vision"),
    "WACV": ("CV", r"\bwacv\b|winter conference on applications of computer vision"),
    # --- NLP 학회 ---
    "ACL": ("NLP", r"\bacl\b|annual meeting of the association for computational linguistics"),
    "EMNLP": ("NLP", r"\bemnlp\b|empirical methods in natural language processing"),
    "NAACL": ("NLP", r"\bnaacl\b|north american chapter of the association for computational"),
    # --- 데이터마이닝 / 기타 ---
    "KDD": ("DM", r"\bkdd\b|knowledge discovery and data mining"),
    "MICCAI": ("Med", r"\bmiccai\b|medical image computing and computer assisted intervention"),
    # --- 저널 ---
    "TPAMI": ("CV", r"\btpami\b|transactions on pattern analysis and machine intelligence"),
    "IJCV": ("CV", r"\bijcv\b|international journal of computer vision"),
    "TIP": ("CV", r"\btip\b|ieee transactions on image processing"),
    "JMLR": ("ML", r"\bjmlr\b|journal of machine learning research"),
    "TMLR": ("ML", r"\btmlr\b|transactions on machine learning research"),
    "TNNLS": ("ML", r"transactions on neural networks and learning systems"),
    "NMI": ("ML", r"nature machine intelligence"),
    "PR": ("CV", r"^pattern recognition$|\bpattern recognition\b(?!.*letters)"),
    "MedIA": ("Med", r"medical image analysis"),
}

_COMPILED = {k: (field, re.compile(pat)) for k, (field, pat) in TIER1.items()}

# 워크숍/데모/포스터 트랙 등 본회의가 아닌 것들을 배제.
_EXCLUDE = re.compile(
    r"\bworkshop|\bworkshops\b|companion|\bdemo\b|demonstration|tutorial|"
    r"doctoral consortium|student research|findings of the association|"
    r"\barxiv\b|preprint|\bcorr\b|pattern recognition letters"
)


def match_venue(*candidates: str | None) -> tuple[str, str] | None:
    """venue 후보 문자열들에서 tier-1 학회/저널을 찾아 (canonical, 분야) 반환.

    ACL Findings는 본회의가 아니므로 제외한다.
    """
    for raw in candidates:
        if not raw:
            continue
        n = norm_title(raw)
        if not n or _EXCLUDE.search(n):
            continue
        for canon, (field, rx) in _COMPILED.items():
            if rx.search(n):
                return canon, field
    return None
