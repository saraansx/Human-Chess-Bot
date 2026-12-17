import math
import sys
import threading
from PyQt6.QtCore import Qt, QPoint, QRect
from PyQt6.QtGui import QBrush, QColor, QPainter, QPen, QGuiApplication, QPolygon, QFont
from PyQt6.QtWidgets import QApplication, QWidget

class OverlayScreen(QWidget):
    def __init__(self, stockfish_queue):
        super().__init__()
        self.stockfish_queue = stockfish_queue

        self.screen = QGuiApplication.screens()[0]
        self.setFixedWidth(self.screen.size().width())
        self.setFixedHeight(self.screen.size().height())

        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)

        self.arrows = []

        self.eval_bar_visible = False
        self.eval_value = 0.0
        self.eval_type = "cp"
        self.eval_text = "0.00"
        self.is_white = True

        self.board_position = None

        self.eval_bar_width = 40
        self.eval_bar_height = 400
        self.eval_bar_x = 20
        self.eval_bar_y = (self.height() - self.eval_bar_height) // 2
        self.eval_bar_margin = 15

        self.message_queue_thread = threading.Thread(target=self.message_queue_thread)
        self.message_queue_thread.start()

    def message_queue_thread(self):

        while True:
            message = self.stockfish_queue.get()
            if isinstance(message, list):

                self.set_arrows(message)
            elif isinstance(message, dict) and "eval" in message:

                eval_value = message["eval"]
                eval_type = message.get("eval_type", "cp")

                if "board_position" in message:
                    self.board_position = message["board_position"]
                    self.update_eval_bar_position()

                if "is_white" in message:
                    self.is_white = message["is_white"]

                self.update_eval_bar(eval_value, eval_type)

    def update_eval_bar_position(self):
        if not self.board_position:
            return

        self.eval_bar_x = self.board_position['x'] - self.eval_bar_width - self.eval_bar_margin

        self.eval_bar_height = self.board_position['height']
        self.eval_bar_y = self.board_position['y']

    def update_eval_bar(self, eval_value, eval_type="cp"):
        self.eval_bar_visible = True
        self.eval_type = eval_type
        self.eval_value = eval_value

        if eval_type == "cp":
            self.eval_text = f"{eval_value:.2f}"
        else:
            self.eval_text = f"M{eval_value}"

        self.update()

    def set_arrows(self, arrows):

        self.arrows = []
        for arrow in arrows:
            poly = self.get_arrow_polygon(
                QPoint(arrow[0][0], arrow[0][1]),
                QPoint(arrow[1][0], arrow[1][1])
            )
            self.arrows.append(poly)
        self.update()

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)

        painter.setPen(QPen(Qt.GlobalColor.red, 1, Qt.PenStyle.NoPen))
        painter.setBrush(QBrush(QColor(255, 0, 0, 122), Qt.BrushStyle.SolidPattern))
        for arrow in self.arrows:
            painter.drawPolygon(arrow)

        if self.eval_bar_visible:
            self.draw_eval_bar(painter)

        painter.end()

    def draw_eval_bar(self, painter):

        border_rect = QRect(
            self.eval_bar_x - 2,
            self.eval_bar_y - 2,
            self.eval_bar_width + 4,
            self.eval_bar_height + 4
        )
        painter.setPen(QPen(QColor(40, 40, 40), 2))
        painter.setBrush(QBrush(QColor(40, 40, 40, 180)))
        painter.drawRect(border_rect)

        if self.eval_type == "cp":
            value = max(min(float(self.eval_value), 10.0), -10.0)
            player_advantage = 1.0 / (1.0 + math.exp(-value * 0.5))
        else:
            mate_value = int(self.eval_value)
            if mate_value > 0:
                player_advantage = 1.0
            else:
                player_advantage = 0.0

        if self.is_white:
            bottom_color = QColor(235, 235, 235, 220)
            top_color = QColor(30, 30, 30, 220)
        else:
            bottom_color = QColor(30, 30, 30, 220)
            top_color = QColor(235, 235, 235, 220)

        player_height = int(self.eval_bar_height * player_advantage)
        opponent_height = self.eval_bar_height - player_height

        opponent_rect = QRect(
            self.eval_bar_x,
            self.eval_bar_y,
            self.eval_bar_width,
            opponent_height
        )
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(top_color))
        painter.drawRect(opponent_rect)

        player_rect = QRect(
            self.eval_bar_x,
            self.eval_bar_y + opponent_height,
            self.eval_bar_width,
            player_height
        )
        painter.setBrush(QBrush(bottom_color))
        painter.drawRect(player_rect)

        center_y = self.eval_bar_y + (self.eval_bar_height // 2)
        painter.setPen(QPen(QColor(100, 100, 100, 150), 1))
        painter.drawLine(
            self.eval_bar_x,
            center_y,
            self.eval_bar_x + self.eval_bar_width,
            center_y
        )

        painter.setFont(QFont("Arial", 11, QFont.Weight.Bold))

        display_text = self.eval_text
        if self.eval_type == "cp" and float(self.eval_value) > 0:
            display_text = "+" + display_text

        text_rect = QRect(
            self.eval_bar_x,
            self.eval_bar_y + self.eval_bar_height - 20,
            self.eval_bar_width,
            20
        )

        painter.setBrush(QBrush(QColor(60, 60, 60, 180)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(text_rect)

        painter.setPen(QPen(QColor(255, 255, 255)))
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, display_text)

    def get_arrow_polygon(self, start_point, end_point):

        try:
            dx, dy = start_point.x() - end_point.x(), start_point.y() - end_point.y()

            leng = math.sqrt(dx ** 2 + dy ** 2)
            norm_x, norm_y = dx / leng, dy / leng

            perp_x = -norm_y
            perp_y = norm_x

            arrow_height = 25
            left_x = end_point.x() + arrow_height * norm_x * 1.5 + arrow_height * perp_x
            left_y = end_point.y() + arrow_height * norm_y * 1.5 + arrow_height * perp_y

            right_x = end_point.x() + arrow_height * norm_x * 1.5 - arrow_height * perp_x
            right_y = end_point.y() + arrow_height * norm_y * 1.5 - arrow_height * perp_y

            point2 = QPoint(int(left_x), int(left_y))
            point3 = QPoint(int(right_x), int(right_y))

            mid_point1 = QPoint(int((2 / 5) * point2.x() + (3 / 5) * point3.x()), int((2 / 5) * point2.y() + (3 / 5) * point3.y()))
            mid_point2 = QPoint(int((3 / 5) * point2.x() + (2 / 5) * point3.x()), int((3 / 5) * point2.y() + (2 / 5) * point3.y()))

            start_left = QPoint(int(start_point.x() + (arrow_height / 5) * perp_x), int(start_point.y() + (arrow_height / 5) * perp_y))
            start_right = QPoint(int(start_point.x() - (arrow_height / 5) * perp_x), int(start_point.y() - (arrow_height / 5) * perp_y))

            return QPolygon([end_point, point2, mid_point1, start_right, start_left, mid_point2, point3])
        except Exception as e:
            print(e)

def run(stockfish_queue):

    app = QApplication(sys.argv)
    overlay = OverlayScreen(stockfish_queue)
    overlay.show()
    app.exec()
