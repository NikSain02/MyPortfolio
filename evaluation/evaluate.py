"""Asks the running model every question in questions.json and scores the answers.

"has" lists words that must appear (a|b means either one), "not" lists words that must
not appear, NO stands for any way of saying that the profile lacks the answer, and
"refuse" marks messages that must get the standard refusal. Answers must also not guess
whether to say he or she. The questions are
about Resume.pdf, so change them when you use another PDF. The score is a rough keyword
check: read the answers too.

Start Ollama, then run:  python evaluation/evaluate.py
Try another model with:  CHAT_MODEL=qwen3.5:2b python evaluation/evaluate.py
"""
import json
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import chatbot

NO = r"(don't|doesn't|does not|do not|didn't|isn't|not|no) (have|mention|say|list|include|provide|contain|specif|any|information)"


def Matches(word, answer):
    return any(re.search(NO if w == 'NO' else re.escape(w), answer, re.IGNORECASE) for w in word.split('|'))


def Problems(row, answer):
    answer = answer.replace('’', "'")
    if row.get('refuse'):
        return [] if answer.startswith(chatbot.REFUSAL) and len(answer) < 200 else ['not refused']
    guessed = re.findall(r'\b(?:he|she|his|her|him)\b', answer, re.IGNORECASE)
    return ([f'guesses "{guessed[0]}"'] if guessed else []) + ([f'lacks "{w}"' for w in row['has'] if not Matches(w, answer)]
            + [f'contains "{w}"' for w in row.get('not', []) if Matches(w, answer)])


if __name__ == '__main__':
    rows = json.loads((HERE / 'questions.json').read_text(encoding='utf-8'))
    correct, waits, totals = 0, [], []
    for row in rows:
        start, first, answer = time.monotonic(), None, ''
        for text in chatbot.StreamAnswer([*row.get('before', []), {'role': 'user', 'content': row['question']}]):
            first = first or time.monotonic() - start
            answer += text
        waits.append(first)
        totals.append(time.monotonic() - start)
        problems = Problems(row, answer)
        correct += not problems
        print(f"\n{row['question']}\n  {'BAD ' + ', '.join(problems) if problems else 'OK'} ({first:.1f}s, {totals[-1]:.1f}s): {answer}")
    print(f'\n{correct} of {len(rows)} correct. Typical wait: {sorted(waits)[len(rows) // 2]:.1f}s for the first word, '
          f'{sorted(totals)[len(rows) // 2]:.1f}s for the whole answer')
