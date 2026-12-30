"""Asks the questions in questions.json before and after fine-tuning, and scores the answers.

"has" lists words that must appear (a|b means either one), "not" lists words that must
not appear, and NO stands for any way of saying that the profile lacks the answer. The
questions are about Resume.pdf, so change them when you use another PDF. The score is a
rough keyword check: read the answers too.

Run it with:  python finetune/evaluate.py
"""
import json
import re
import sys
from pathlib import Path

from mlx_lm import batch_generate, load

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import chatbot

MODEL = 'mlx-community/Llama-3.2-3B-Instruct-4bit'
NO = r"(don't|doesn't|does not|do not|didn't|isn't|not|no) (have|mention|say|list|include|provide|contain|specif|any|information)"


def Matches(word, answer):
    return any(re.search(NO if w == 'NO' else re.escape(w), answer, re.IGNORECASE) for w in word.split('|'))


def Problems(row, answer):
    answer = answer.replace('’', "'")
    return ([f'lacks "{w}"' for w in row['has'] if not Matches(w, answer)]
            + [f'contains "{w}"' for w in row.get('not', []) if Matches(w, answer)])


def Ask(rows, adapter=None):
    model, tokenizer = load(MODEL, adapter_path=adapter)
    prompts = [tokenizer.apply_chat_template(chatbot.BuildMessages([{'role': 'user', 'content': row['question']}]),
                                             add_generation_prompt=True, return_dict=False) for row in rows]
    # A few at a time, to limit memory use
    return [text.strip() for i in range(0, len(prompts), 4)
            for text in batch_generate(model, tokenizer, prompts[i:i + 4], max_tokens=chatbot.MAX_TOKENS).texts]


if __name__ == '__main__':
    rows = json.loads((HERE / 'questions.json').read_text(encoding='utf-8'))
    results = {'before': Ask(rows), 'after': Ask(rows, str(HERE / 'model'))}
    for i, row in enumerate(rows):
        print(f"\n{row['question']}")
        for name, answers in results.items():
            problems = Problems(row, answers[i])
            print(f"  {name:6} {'OK ' if not problems else 'BAD'} {answers[i]}{'  <-- ' + ', '.join(problems) if problems else ''}")
    print()
    for name, answers in results.items():
        print(f'{name}: {sum(not Problems(row, a) for row, a in zip(rows, answers))} of {len(rows)} correct')
