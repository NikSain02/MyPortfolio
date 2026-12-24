"""Fetches public LeetCode statistics and prepares them for leetcode.html."""
import json
import logging
import ssl
import threading
import time
from datetime import datetime, timedelta, timezone
from http.client import HTTPException
from urllib.request import Request, urlopen

import certifi

CACHE_SECONDS = 3600
RETRY_SECONDS = 60  # wait after a failed request before trying again
MAX_TOPICS = 10
MAX_RECENT = 5

QUERY = """
query($username: String!) {
  allQuestionsCount { difficulty count }
  matchedUser(username: $username) {
    username
    profile { ranking }
    submitStatsGlobal { acSubmissionNum { difficulty count } }
    userCalendar { submissionCalendar }
    languageProblemCount { languageName problemsSolved }
    tagProblemCounts {
      advanced { tagName problemsSolved }
      intermediate { tagName problemsSolved }
      fundamental { tagName problemsSolved }
    }
  }
  userContestRanking(username: $username) { rating attendedContestsCount }
  recentAcSubmissionList(username: $username, limit: 20) { title titleSlug timestamp }
}
"""

log = logging.getLogger(__name__)
lock = threading.Lock()
cache = {'stats': None, 'refresh_at': 0}


def GetStats(username):
    """Return the statistics, or None if LeetCode has never answered."""
    with lock:
        if time.monotonic() >= cache['refresh_at']:
            try:
                cache['stats'] = BuildStats(Fetch(username), datetime.now(timezone.utc).date())
                cache['refresh_at'] = time.monotonic() + CACHE_SECONDS
            except (OSError, HTTPException, ValueError, KeyError, TypeError):
                # Keep showing the previous statistics, if there are any
                log.exception('LeetCode statistics could not be loaded')
                cache['refresh_at'] = time.monotonic() + RETRY_SECONDS
        return cache['stats']


def Fetch(username):
    request = Request(
        'https://leetcode.com/graphql',
        data=json.dumps({'query': QUERY, 'variables': {'username': username}}).encode(),
        headers={
            'Content-Type': 'application/json',
            'Referer': 'https://leetcode.com/',
            'User-Agent': 'Mozilla/5.0 (compatible; portfolio-site)',
        },
    )
    context = ssl.create_default_context(cafile=certifi.where())
    with urlopen(request, timeout=8, context=context) as response:
        data = json.load(response)['data']
    if not data['matchedUser']:
        raise ValueError('LeetCode user not found, check LEETCODE_USERNAME')
    return data


def BuildStats(data, today):
    user = data['matchedUser']
    solved = {row['difficulty']: row['count'] for row in user['submitStatsGlobal']['acSubmissionNum']}
    available = {row['difficulty']: row['count'] for row in data['allQuestionsCount']}

    difficulties = []
    for name in ('Easy', 'Medium', 'Hard'):
        share = 100 * solved[name] / available[name]
        difficulties.append((name, solved[name], f'{solved[name]:,} of {available[name]:,} ({share:.1f}%)'))

    tags = [tag for group in user['tagProblemCounts'].values() for tag in group]
    topics = [(tag['tagName'], tag['problemsSolved']) for tag in tags]
    languages = [(row['languageName'], row['problemsSolved']) for row in user['languageProblemCount']]

    calendar = json.loads((user['userCalendar'] or {}).get('submissionCalendar') or '{}')
    submissions = {
        datetime.fromtimestamp(int(stamp), timezone.utc).date(): count
        for stamp, count in calendar.items() if count
    }
    contest = data['userContestRanking'] or {}

    # Newest first; keep only the latest entry for a problem solved repeatedly
    recent = {}
    for row in data['recentAcSubmissionList'] or []:
        recent.setdefault(row['titleSlug'], row)

    return {
        'username': user['username'],
        'total': solved['All'],
        'available': available['All'],
        'ranking': user['profile']['ranking'],
        'rating': round(contest['rating']) if contest.get('attendedContestsCount') else None,
        'difficulties': Bars(difficulties),
        'topics': Bars(TopRows(topics)),
        'languages': Bars(TopRows(languages)),
        'activity': BuildActivity(submissions, today),
        'recent': [
            {
                'title': row['title'],
                'slug': row['titleSlug'],
                'date': datetime.fromtimestamp(int(row['timestamp']), timezone.utc).date(),
            }
            for row in list(recent.values())[:MAX_RECENT]
        ],
    }


def TopRows(rows):
    rows = sorted((row for row in rows if row[1]), key=lambda row: (-row[1], row[0]))
    return [(name, count, f"{count:,} problem{'' if count == 1 else 's'}") for name, count in rows[:MAX_TOPICS]]


def Bars(rows):
    """Add bar widths. The longest bar takes 80%, leaving room for its number."""
    largest = max((count for _, count, _ in rows), default=0) or 1
    return [
        {'name': name, 'count': count, 'detail': detail, 'width': round(80 * count / largest, 2)}
        for name, count, detail in rows
    ]


def BuildActivity(submissions, today):
    """Lay the past year out as columns of weeks, starting on Sundays."""
    first = today - timedelta(days=364)
    start = first - timedelta(days=(first.weekday() + 1) % 7)
    cells, months = [], []
    longest = run = 0
    for offset in range((today - start).days + 1):
        day = start + timedelta(days=offset)
        if day < first:
            continue
        count = submissions.get(day, 0)
        run = run + 1 if count else 0
        longest = max(longest, run)
        week = offset // 7
        if day.day == 1:
            months.append({'week': week, 'name': day.strftime('%b')})
        cells.append({'day': day, 'week': week, 'weekday': offset % 7, 'count': count, 'level': Level(count)})
    return {
        'cells': cells,
        'months': months,
        'weeks': cells[-1]['week'] + 1,
        'active': [cell for cell in reversed(cells) if cell['count']],
        'submissions': sum(cell['count'] for cell in cells),
        'longest_streak': longest,
    }


def Level(count):
    """Heatmap colour step. Keep in step with the legend in leetcode.html."""
    return sum(count >= limit for limit in (1, 3, 6, 10))
