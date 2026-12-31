"""The fixtures of ePiframe for plugins (``epiframe.plugins.testing``: the plugin
is the package ``sky_ePiframe`` whatever the name of the checkout folder, the
problems it reports go to a file of the test). The tests run in the time zone
of a frame."""

import os
import time

pytest_plugins = ["epiframe.plugins.testing"]

os.environ["TZ"] = "Europe/Warsaw"
time.tzset()
