"""Loads the website's text from content.yaml."""
import logging
import threading
from pathlib import Path

import yaml

PATH = Path(__file__).resolve().parent / 'content.yaml'

lock = threading.Lock()
cache = {'changed': None, 'content': None}


def GetContent():
    """Return the text, reading the file again whenever it has changed.

    If an edit contains a mistake, the site keeps showing the last text that worked.
    """
    with lock:
        try:
            changed = PATH.stat().st_mtime_ns
            if changed != cache['changed']:
                cache['changed'] = changed
                content = yaml.safe_load(PATH.read_text(encoding='utf-8'))
                if not isinstance(content, dict):
                    raise ValueError('the file is empty or is not a list of sections')
                cache['content'] = content
        except (OSError, ValueError, yaml.YAMLError) as error:
            logging.getLogger(__name__).error('content.yaml could not be read: %s', error)
        if cache['content'] is None:
            raise RuntimeError('content.yaml could not be read. The log message above says where the mistake is')
        return cache['content']
