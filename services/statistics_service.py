# services/statistics_service.py - 统计与报告服务
from collections import defaultdict
from typing import Dict, Any, List
from infra.logger import get_logger

log = get_logger("statistics")


class StatisticsService:
    """统计服务：正确率、耗时、错题报告"""

    def generate_report(self, data_manager) -> Dict[str, Any]:
        banks = data_manager.question_banks
        total_answered = 0
        total_correct = 0
        by_type = defaultdict(lambda: {"answered": 0, "correct": 0})
        by_bank = []
        weakness = []

        type_names = {1: "单选题", 2: "多选题", 3: "判断题", 4: "填空题", 5: "简答题"}

        for bank in banks.values():
            bank_answered = 0
            bank_correct = 0

            for q in bank.questions:
                if q.user_answer is not None:
                    total_answered += 1
                    bank_answered += 1
                    by_type[q.question_type]["answered"] += 1

                    if q.is_correct:
                        total_correct += 1
                        bank_correct += 1
                        by_type[q.question_type]["correct"] += 1
                    else:
                        weakness.append({
                            "bank_name": bank.name,
                            "question_id": q.id,
                            "question_text": q.question_text[:80],
                            "question_type": type_names.get(q.question_type, "未知"),
                        })

            bank_accuracy = round(bank_correct / bank_answered * 100, 2) if bank_answered else 0
            by_bank.append({
                "name": bank.name,
                "total": len(bank.questions),
                "answered": bank_answered,
                "correct": bank_correct,
                "accuracy": bank_accuracy,
            })

        overall_accuracy = round(total_correct / total_answered * 100, 2) if total_answered else 0

        type_stats = {}
        for t, stats in by_type.items():
            type_stats[type_names.get(t, f"类型{t}")] = {
                "answered": stats["answered"],
                "correct": stats["correct"],
                "accuracy": round(stats["correct"] / stats["answered"] * 100, 2) if stats["answered"] else 0,
            }

        return {
            "total_answered": total_answered,
            "total_correct": total_correct,
            "overall_accuracy": overall_accuracy,
            "by_type": type_stats,
            "by_bank": by_bank,
            "weakness_top20": weakness[:20],
        }

    def get_wrong_question_report(self, data_manager) -> List[Dict[str, Any]]:
        wrong_list = []
        for bank in data_manager.question_banks.values():
            for q in bank.questions:
                if q.is_correct is False:
                    wrong_list.append({
                        "bank_name": bank.name,
                        "question_text": q.question_text[:100],
                        "question_type": q.question_type,
                        "user_answer": q.user_answer,
                        "correct_answer": q.correct_answer,
                        "explanation": q.explanation,
                    })
        return wrong_list


statistics_service = StatisticsService()