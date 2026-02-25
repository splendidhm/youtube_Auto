import os
import sys
from pathlib import Path


def _bootstrap_qt_plugin_path() -> None:
    """
    Windows 환경에서 Qt platform plugin(qwindows.dll) 경로 자동 설정.
    """
    try:
        import PyQt5
    except Exception:
        return

    pyqt_dir = Path(PyQt5.__file__).resolve().parent
    qt_root = pyqt_dir / "Qt5"
    plugin_dir = qt_root / "plugins"
    platform_dir = plugin_dir / "platforms"
    bin_dir = qt_root / "bin"

    if platform_dir.exists():
        os.environ["QT_QPA_PLATFORM_PLUGIN_PATH"] = str(platform_dir)

    if plugin_dir.exists():
        prev = os.environ.get("QT_PLUGIN_PATH", "")
        os.environ["QT_PLUGIN_PATH"] = f"{plugin_dir}{os.pathsep}{prev}" if prev else str(plugin_dir)

    # Qt dll 로딩 경로 보강 (Python 3.8+)
    if bin_dir.exists() and hasattr(os, "add_dll_directory"):
        try:
            os.add_dll_directory(str(bin_dir))
        except Exception:
            pass


_bootstrap_qt_plugin_path()

from PyQt5.QtCore import QCoreApplication, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from main import YouTubeShortsPipeline
from prompt_builder import PromptBuilder


class PipelineWorker(QThread):
    log_signal = pyqtSignal(str)
    done_signal = pyqtSignal(bool)

    def __init__(self, topic: str, script: str, upload: bool):
        super().__init__()
        self.topic = topic
        self.script = script
        self.upload = upload

    def run(self):
        pipeline = YouTubeShortsPipeline()
        ok = pipeline.run(
            upload=self.upload,
            forced_topic=self.topic,
            forced_script=self.script,
            progress_callback=self._emit_log,
        )
        self.done_signal.emit(ok)

    def _emit_log(self, msg: str):
        self.log_signal.emit(msg)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("YouTube Shorts Auto")
        self.resize(760, 640)
        self.worker = None
        self.prompt_builder = PromptBuilder()
        self._build_ui()

    def _build_ui(self):
        root = QWidget()
        lay = QVBoxLayout(root)

        lay.addWidget(QLabel("주제 (비우면 자동 생성)"))
        self.topic_input = QLineEdit()
        lay.addWidget(self.topic_input)

        form = QFormLayout()
        self.style_input = QLineEdit()
        self.style_input.setPlaceholderText("예: 과학 상식, 경제 이슈, 미스터리")
        form.addRow("채널 스타일", self.style_input)

        self.tone_combo = QComboBox()
        self.tone_combo.addItems(["빠르고 명확한 구어체", "차분한 설명형", "강한 훅/자극형"])
        form.addRow("톤", self.tone_combo)
        lay.addLayout(form)

        prompt_row = QHBoxLayout()
        self.make_script_prompt_btn = QPushButton("대본 프롬프트 생성")
        self.make_script_prompt_btn.clicked.connect(self.make_script_prompt)
        prompt_row.addWidget(self.make_script_prompt_btn)

        self.make_video_prompt_btn = QPushButton("영상 프롬프트 생성")
        self.make_video_prompt_btn.clicked.connect(self.make_video_prompt)
        prompt_row.addWidget(self.make_video_prompt_btn)
        lay.addLayout(prompt_row)

        lay.addWidget(QLabel("대본 작성용 프롬프트"))
        self.script_prompt_box = QTextEdit()
        self.script_prompt_box.setPlaceholderText("생성된 프롬프트를 LLM에 넣어 대본을 작성하세요.")
        lay.addWidget(self.script_prompt_box)

        prompt_action_row = QHBoxLayout()
        self.copy_prompt_to_script_btn = QPushButton("대본창에 붙여넣기")
        self.copy_prompt_to_script_btn.clicked.connect(self.copy_prompt_to_script)
        prompt_action_row.addWidget(self.copy_prompt_to_script_btn)

        self.save_script_prompt_btn = QPushButton("대본 프롬프트 저장")
        self.save_script_prompt_btn.clicked.connect(self.save_script_prompt)
        prompt_action_row.addWidget(self.save_script_prompt_btn)
        lay.addLayout(prompt_action_row)

        lay.addWidget(QLabel("영상 제작 모델용 프롬프트"))
        self.video_prompt_box = QTextEdit()
        self.video_prompt_box.setPlaceholderText("영상 생성 모델 / 이미지 생성 모델 입력용 프롬프트")
        lay.addWidget(self.video_prompt_box)

        video_prompt_row = QHBoxLayout()
        self.save_video_prompt_btn = QPushButton("영상 프롬프트 저장")
        self.save_video_prompt_btn.clicked.connect(self.save_video_prompt)
        video_prompt_row.addWidget(self.save_video_prompt_btn)
        lay.addLayout(video_prompt_row)

        lay.addWidget(QLabel("대본 (비우면 자동 생성)"))
        self.script_input = QTextEdit()
        self.script_input.setPlaceholderText("직접 대본을 입력하면 그대로 사용합니다.")
        lay.addWidget(self.script_input)

        self.upload_check = QCheckBox("유튜브 업로드 실행")
        self.upload_check.setChecked(False)
        lay.addWidget(self.upload_check)

        row = QHBoxLayout()
        self.run_btn = QPushButton("파이프라인 실행")
        self.run_btn.clicked.connect(self.run_pipeline)
        row.addWidget(self.run_btn)

        self.clear_btn = QPushButton("로그 지우기")
        self.clear_btn.clicked.connect(lambda: self.log_box.clear())
        row.addWidget(self.clear_btn)
        lay.addLayout(row)

        lay.addWidget(QLabel("실행 로그"))
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        lay.addWidget(self.log_box)

        self.setCentralWidget(root)

    def run_pipeline(self):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "안내", "이미 실행 중입니다.")
            return

        topic = self.topic_input.text().strip()
        script = self.script_input.toPlainText().strip()
        upload = self.upload_check.isChecked()

        self.run_btn.setEnabled(False)
        self.log_box.append("실행 시작")

        self.worker = PipelineWorker(topic, script, upload)
        self.worker.log_signal.connect(self.log_box.append)
        self.worker.done_signal.connect(self.on_done)
        self.worker.start()

    def on_done(self, ok: bool):
        self.run_btn.setEnabled(True)
        self.log_box.append("완료" if ok else "실패")

    def make_script_prompt(self):
        topic = self.topic_input.text().strip() or "요즘 사람들이 궁금해할 쇼츠 주제"
        style = self.style_input.text().strip()
        tone = self.tone_combo.currentText().strip()
        prompt = self.prompt_builder.build_script_prompt(topic, style, tone, 30)
        self.script_prompt_box.setPlainText(prompt)
        self.log_box.append("대본 프롬프트 생성 완료")

    def make_video_prompt(self):
        topic = self.topic_input.text().strip() or "요즘 사람들이 궁금해할 쇼츠 주제"
        style = self.style_input.text().strip()
        tone = self.tone_combo.currentText().strip()
        prompt = self.prompt_builder.build_video_prompt(topic, style, tone)
        self.video_prompt_box.setPlainText(prompt)
        self.log_box.append("영상 프롬프트 생성 완료")

    def copy_prompt_to_script(self):
        text = self.script_prompt_box.toPlainText().strip()
        if not text:
            QMessageBox.information(self, "안내", "먼저 대본 프롬프트를 생성하세요.")
            return
        self.script_input.setPlainText(text)
        self.log_box.append("대본창 반영 완료")

    def save_script_prompt(self):
        text = self.script_prompt_box.toPlainText().strip()
        if not text:
            QMessageBox.information(self, "안내", "저장할 대본 프롬프트가 없습니다.")
            return
        path = self.prompt_builder.save_prompt(text, "script_prompt")
        self.log_box.append(f"저장 완료: {path}")

    def save_video_prompt(self):
        text = self.video_prompt_box.toPlainText().strip()
        if not text:
            QMessageBox.information(self, "안내", "저장할 영상 프롬프트가 없습니다.")
            return
        path = self.prompt_builder.save_prompt(text, "video_prompt")
        self.log_box.append(f"저장 완료: {path}")


def main():
    plugin_path = os.environ.get("QT_PLUGIN_PATH", "")
    if plugin_path:
        for path in plugin_path.split(os.pathsep):
            if path:
                QCoreApplication.addLibraryPath(path)

    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
