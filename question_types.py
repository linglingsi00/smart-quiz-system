# question_types.py - 题型定义（单一数据源）
from enum import Enum
from typing import Dict, List, Tuple


class QuestionType(Enum):
    """题型枚举"""
    SINGLE_CHOICE = 1          # 单选题
    MULTIPLE_CHOICE = 2        # 多选题
    TRUE_FALSE = 3             # 判断题
    FILL_BLANK = 4             # 填空题（单空）
    ESSAY = 5                  # 简答题（兼容旧版，等同主观题通用）
    INDEFINITE_CHOICE = 6      # 不定项选择题
    MULTI_BLANK_CHOICE = 7     # 多空逐空选择题
    COMBO_CHOICE = 8           # 组合式选择题
    MATCHING = 9               # 配伍匹配题
    TRUE_FALSE_CORRECTION = 10 # 判断改错题
    MULTI_FILL_BLANK = 11      # 多空填空题
    WORD_BANK_FILL = 12        # 选词填空题
    ORDERING = 13              # 排序题
    CALCULATION_FILL = 14      # 计算填空题
    TERM_EXPLANATION = 15      # 名词解释题
    SHORT_ANSWER = 16          # 简答题
    DISCUSSION = 17            # 论述题
    MATERIAL_ANALYSIS = 18     # 材料分析题
    CASE_ANALYSIS = 19         # 案例分析题
    STEP_CALCULATION = 20      # 步骤型计算题
    WRITING = 21               # 写作题
    PROGRAMMING = 22           # 编程题


TYPE_NAMES: Dict[int, str] = {
    1: "单选题", 2: "多选题", 3: "判断题", 4: "填空题", 5: "简答题",
    6: "不定项选择", 7: "多空选择", 8: "组合选择", 9: "配伍匹配",
    10: "判断改错", 11: "多空填空", 12: "选词填空", 13: "排序题",
    14: "计算填空", 15: "名词解释", 16: "简答题", 17: "论述题",
    18: "材料分析", 19: "案例分析", 20: "步骤计算", 21: "写作题", 22: "编程题",
}

# 客观题（可自动判分）
OBJECTIVE_TYPES = {1, 2, 3, 4, 6, 7, 8, 9, 10, 11, 12, 13, 14}

# 主观题（需人工/AI辅助判分）
SUBJECTIVE_TYPES = {5, 15, 16, 17, 18, 19, 20, 21, 22}

# 使用选项 widgets 的题型
CHOICE_TYPES = {1, 2, 6, 8}

# 使用多选 widgets 的题型
MULTI_SELECT_TYPES = {2, 6}

# 使用文本作答 widgets 的题型
TEXT_ANSWER_TYPES = SUBJECTIVE_TYPES | {4, 11, 14}


def get_type_name(value: int) -> str:
    return TYPE_NAMES.get(value, "未知题型")


def is_objective(value: int) -> bool:
    return value in OBJECTIVE_TYPES


def is_subjective(value: int) -> bool:
    return value in SUBJECTIVE_TYPES


def is_auto_gradable(value: int) -> bool:
    return value in OBJECTIVE_TYPES


def get_type_category(value: int) -> str:
    if is_objective(value):
        return "objective"
    return "subjective"


def get_type_badge_style(value: int) -> str:
    """题型标签颜色：客观题蓝、主观题橙"""
    if is_objective(value):
        return "font-weight: bold; color: #1565C0; font-size: 12pt; background: #E3F2FD; border-radius: 4px; padding: 2px 8px;"
    return "font-weight: bold; color: #E65100; font-size: 12pt; background: #FFF3E0; border-radius: 4px; padding: 2px 8px;"


def all_type_choices() -> List[Tuple[int, str]]:
    """返回 (type_id, display_name) 列表，按编号排序"""
    return [(t.value, TYPE_NAMES[t.value]) for t in QuestionType]


def type_choices_for_combo() -> List[str]:
    return [name for _, name in all_type_choices()]


def type_id_from_combo_index(index: int) -> int:
    choices = all_type_choices()
    if 0 <= index < len(choices):
        return choices[index][0]
    return 1


def combo_index_from_type_id(type_id: int) -> int:
    for i, (tid, _) in enumerate(all_type_choices()):
        if tid == type_id:
            return i
    return 0


def sort_order(type_id: int) -> int:
    return type_id if type_id in TYPE_NAMES else 99
