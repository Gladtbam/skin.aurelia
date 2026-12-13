# SPDX-License-Identifier: GPL-3.0-only
"""Home row lists, opened by the skin:

    plugin://script.aurelia.helper/?content=continue    Continue Watching
    plugin://script.aurelia.helper/?content=nextup      Next Up
"""
import sys
from urllib.parse import parse_qsl

from resources.lib import widgets

if __name__ == "__main__":
    widgets.main(int(sys.argv[1]), dict(parse_qsl(sys.argv[2].lstrip("?"))))
