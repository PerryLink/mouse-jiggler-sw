import logging
import time

import pyautogui

from mouse_jiggler.config import Config

logger = logging.getLogger("mouse_jiggler")


class Jiggler:
    """鼠标抖动核心逻辑。"""

    def __init__(self, config: Config) -> None:
        self._config = config
        self._running = False

    def jiggle_once(self) -> None:
        """移动鼠标左 distance 像素，再移回。"""
        distance = self._config.get("distance")
        try:
            x, y = pyautogui.position()
            pyautogui.moveRel(-distance, 0, duration=0.1)
            pyautogui.moveRel(distance, 0, duration=0.1)
            logger.debug("Jiggled mouse at (%d, %d) distance=%d", x, y, distance)
        except pyautogui.FailSafeException:
            logger.warning("FailSafe triggered (mouse at corner), skipping jiggle")

    def run(self) -> None:
        """主循环：每隔 interval 秒调用一次 jiggle_once，直到 stop() 被调用。"""
        self._running = True
        logger.info("Jiggler started")
        while self._running:
            self.jiggle_once()
            interval = self._config.get("interval")
            # 分段 sleep 以便快速响应 stop()
            for _ in range(max(1, int(interval * 10))):
                if not self._running:
                    break
                time.sleep(0.1)
        logger.info("Jiggler stopped")

    def stop(self) -> None:
        """请求停止主循环。"""
        self._running = False
