import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data_models import Question
from question_grading import score_answer, check_answer


def test_single_choice():
    q = Question(id="1", question_type=1, question_text="t", options=["a", "b"], correct_answer="A")
    assert score_answer(q, 0) == 1.0
    assert score_answer(q, 1) == 0.0


def test_multiple_proportional():
    q = Question(id="2", question_type=2, question_text="t", options=["a", "b", "c"],
                 correct_answer="AB", scoring_rule="proportional")
    assert score_answer(q, [0]) == 0.5
    assert score_answer(q, [0, 1]) == 1.0
    assert score_answer(q, [0, 2]) == 0.0


def test_multi_fill():
    q = Question(id="3", question_type=11, question_text="t",
                 blank_answers=[["hello", "hi"], ["world"]])
    assert score_answer(q, ["hello", "world"]) == 1.0
    assert score_answer(q, ["hi", "world"]) == 1.0
    assert score_answer(q, ["hello", "x"]) == 0.5


def test_calculation():
    q = Question(id="4", question_type=14, question_text="t", correct_answer="3.14", tolerance=0.01)
    assert score_answer(q, "3.141") == 1.0
    assert score_answer(q, "3.2") == 0.0


if __name__ == "__main__":
    test_single_choice()
    test_multiple_proportional()
    test_multi_fill()
    test_calculation()
    print("all passed")
