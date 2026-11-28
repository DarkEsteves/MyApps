"""
TGAImagetoPNG — Icarus Converter
Converte ficheiros .tga para .png com perfil sRGB e fundo transparente.
Compatível com PySide6 e temas externos (ex: qt-material, QDarkStyle).
"""

import sys, os, threading, traceback, configparser, logging
from pathlib import Path

# ── Log de ficheiro (mais recente primeiro) ───────────────────────────────────
_LOG_DIR  = Path(__file__).parent / 'Data' / 'Logs'
_LOG_DIR.mkdir(exist_ok=True)
_LOG_FILE = _LOG_DIR / 'TGAImagetoPNG.log'

def _setup_logging():
    # Ler conteúdo existente
    existing = ''
    if _LOG_FILE.exists():
        try:
            existing = _LOG_FILE.read_text(encoding='utf-8')
        except Exception:
            existing = ''

    # Handler que escreve no início do ficheiro
    class PrependFileHandler(logging.FileHandler):
        def emit(self, record):
            try:
                msg = self.format(record) + '\n'
                current = ''
                if _LOG_FILE.exists():
                    current = _LOG_FILE.read_text(encoding='utf-8')
                _LOG_FILE.write_text(msg + current, encoding='utf-8')
            except Exception:
                self.handleError(record)

    handler = PrependFileHandler(_LOG_FILE, mode='a', encoding='utf-8', delay=True)
    handler.setFormatter(logging.Formatter('%(asctime)s [%(levelname)s] %(message)s'))
    logging.getLogger().addHandler(handler)
    logging.getLogger().setLevel(logging.DEBUG)

_setup_logging()

def _excepthook(exc_type, exc_value, exc_tb):
    logging.critical(''.join(traceback.format_exception(exc_type, exc_value, exc_tb)))
    sys.__excepthook__(exc_type, exc_value, exc_tb)
sys.excepthook = _excepthook
logging.info('=== TGAImagetoPNG arranque ===')

# Criar INI com valores por defeito se não existir
def _init_ini():
    if getattr(sys, 'frozen', False):
        _ini = Path(sys.executable).parent / 'TGAImagetoPNG.ini'
    else:
        _ini = Path(__file__).parent / 'TGAImagetoPNG.ini'
    if not _ini.exists():
        cfg = configparser.ConfigParser()
        cfg['settings'] = {
            'last_src': '',
            'last_dst': '',
            'lang':     'pt',
            'style':    'Fusion',
        }
        with open(_ini, 'w', encoding='utf-8') as f:
            cfg.write(f)
        logging.info(f'INI criado em: {_ini}')
_init_ini()
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QRadioButton, QCheckBox,
    QButtonGroup, QGroupBox, QTextEdit, QProgressBar, QFileDialog,
    QSizePolicy, QComboBox
)
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import QStyleFactory
from PySide6.QtCore import Qt, Signal, QObject, QThread
from PIL import Image, ImageCms, ImageDraw
import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull


# ── Caminhos base ──────────────────────────────────────────────────────────────
# .py está na raiz do projeto — Data/ é uma subpasta
if getattr(sys, 'frozen', False):
    _ROOT   = Path(sys.executable).parent       # dist/APP/
    _BUNDLE = Path(sys._MEIPASS) / 'Data'       # ficheiros embutidos no exe
else:
    _ROOT   = Path(__file__).parent             # raiz do projeto
    _BUNDLE = _ROOT / 'Data'                    # Data/ normal

_DATA    = _ROOT   / 'Data'                     # pasta Data/ externa
INI_FILE = _ROOT   / 'TGAImagetoPNG.ini'             # sempre na raiz
LANG_DIR = _DATA   / 'Lang'                     # sempre em Data/Lang/ (externa)


# ── Língua ─────────────────────────────────────────────────────────────────────
def load_lang(code: str = 'pt') -> configparser.ConfigParser:
    cfg  = configparser.ConfigParser()
    path = LANG_DIR / f'Lang{code.upper()}.ini'
    if not path.exists():
        path = LANG_DIR / 'LangPT.ini'
    cfg.read(path, encoding='utf-8')
    return cfg

def t(cfg: configparser.ConfigParser, section: str, key: str, **kw) -> str:
    try:
        val = cfg[section][key]
        return val.format(**kw) if kw else val
    except Exception:
        return f'[{key}]'


# ── Configuração persistente ───────────────────────────────────────────────────
def load_settings() -> dict:
    cfg = configparser.ConfigParser()
    cfg.read(INI_FILE, encoding='utf-8')
    s = cfg['settings'] if 'settings' in cfg else {}
    return {
        'src':   s.get('last_src', ''),
        'dst':   s.get('last_dst', ''),
        'lang':  s.get('lang', 'pt'),
        'style': s.get('style', 'Fusion'),
        'win_x': s.get('win_x', ''),
        'win_y': s.get('win_y', ''),
    }

def save_settings(src: str, dst: str, lang: str, style: str = 'Fusion',
                   win_x: str = '', win_y: str = ''):
    cfg = configparser.ConfigParser()
    cfg['settings'] = {
        'last_src': src, 'last_dst': dst,
        'lang': lang, 'style': style,
        'win_x': win_x, 'win_y': win_y,
    }
    with open(INI_FILE, 'w', encoding='utf-8') as f:
        cfg.write(f)


# ── Lógica de conversão ────────────────────────────────────────────────────────
def detect_bg_color(arr):
    H, W = arr.shape[:2]
    corners = [arr[0,0], arr[0,W-1], arr[H-1,0], arr[H-1,W-1],
               arr[0,W//2], arr[H-1,W//2], arr[H//2,0], arr[H//2,W-1]]
    b = np.mean(corners)
    return "white" if b > 200 else ("black" if b < 50 else "other")


def remove_background(arr):
    H, W = arr.shape[:2]
    bg_color = detect_bg_color(arr)
    if bg_color == "white":
        th = 240
        bg_px = (arr[:,:,0]>th)&(arr[:,:,1]>th)&(arr[:,:,2]>th)
        def cleanup(f, a):
            s = ndimage.generate_binary_structure(2,2)
            e = f & ~ndimage.binary_erosion(f,s,iterations=1)
            return f & ~(e&(a[:,:,0]>230)&(a[:,:,1]>230)&(a[:,:,2]>230))
    else:
        th = 15
        bg_px = (arr[:,:,0]<th)&(arr[:,:,1]<th)&(arr[:,:,2]<th)
        def cleanup(f, a):
            s = ndimage.generate_binary_structure(2,2)
            e = f & ~ndimage.binary_erosion(f,s,iterations=1)
            return f & ~(e&(a[:,:,0]<20)&(a[:,:,1]<20)&(a[:,:,2]<20))

    labeled, _ = ndimage.label(bg_px)
    blbls = set()
    for edge in [labeled[0,:],labeled[-1,:],labeled[:,0],labeled[:,-1]]:
        blbls.update(edge.tolist())
    blbls.discard(0)
    bg = np.zeros((H,W), dtype=bool)
    for l in blbls: bg |= (labeled==l)
    bag = ~bg
    yx = np.argwhere(bag)
    if len(yx) < 4: return bag
    try:
        hull = ConvexHull(yx)
        hi = Image.new('L',(W,H),0)
        ImageDraw.Draw(hi).polygon([(int(x),int(y)) for y,x in yx[hull.vertices]], fill=255)
        hm = np.array(hi) > 0
    except: hm = bag
    s = ndimage.generate_binary_structure(2,2)
    f = (hm|bag)&~bg
    f = ndimage.binary_fill_holes(f)
    f = cleanup(f, arr)
    return ndimage.binary_fill_holes(f)


def unique_dst(dst):
    if not dst.exists(): return dst
    i = 2
    while True:
        c = dst.with_stem(f"{dst.stem}_{i}")
        if not c.exists(): return c
        i += 1


def fix_all_white(img):
    arr = np.array(img)
    alpha, rgb = arr[:,:,3], arr[:,:,:3]
    op = alpha > 0
    if op.sum()==0 or rgb[op].min()<=200: return img
    r = arr.copy(); r[op,0]=r[op,1]=r[op,2]=0
    return Image.fromarray(r,'RGBA')


def convert_tga(src, dst, remove_bg, size_mode, conflict, lc, log_fn):
    try:
        img = Image.open(src)
        has_alpha = img.mode=='RGBA' or 'transparency' in getattr(img,'info',{})
        if remove_bg:
            if has_alpha:
                out = img.convert('RGBA')
            else:
                arr = np.array(img.convert('RGB'))
                m = remove_background(arr)
                rgba = np.zeros((*arr.shape[:2],4), dtype=np.uint8)
                rgba[:,:,:3]=arr; rgba[m,3]=255; rgba[~m,3]=0
                out = Image.fromarray(rgba,'RGBA')
        else:
            out = img.convert('RGBA')

        out = fix_all_white(out)

        size_map = {"16":16,"32":32,"64":64,"128":128,"256":256,"512":512}
        if size_mode in size_map:
            s = size_map[size_mode]
            out = out.resize((s,s), Image.LANCZOS)

        srgb = ImageCms.createProfile('sRGB')
        icc  = ImageCms.ImageCmsProfile(srgb).tobytes()
        dst.parent.mkdir(parents=True, exist_ok=True)
        action = ""
        if dst.exists():
            if conflict=="rename":
                dst=unique_dst(dst); action="  "+t(lc,'log','renamed',name=dst.name)
            else:
                action="  "+t(lc,'log','replaced')
        out.save(dst,'PNG',icc_profile=icc)
        log_fn(f"  ✓  {src.name}  →  {dst.name}  [{out.width}×{out.height}]{action}")
        return True, ""
    except Exception:
        log_fn(f"  ✗  {src.name}  →  ERRO")
        return False, f"{src}\n{traceback.format_exc()}"


def find_tga(folder):
    return list(folder.rglob('*.tga')) + list(folder.rglob('*.TGA'))


# ── Worker thread ──────────────────────────────────────────────────────────────
class Signals(QObject):
    log      = Signal(str)
    log_err  = Signal(str)
    progress = Signal(int, int)
    done     = Signal(int, int, list)

class Worker(QThread):
    def __init__(self, folder, out_folder, remove_bg, keep_struct,
                 size_mode, conflict, lc):
        super().__init__()
        self.folder=folder; self.out_folder=out_folder
        self.remove_bg=remove_bg; self.keep_struct=keep_struct
        self.size_mode=size_mode; self.conflict=conflict; self.lc=lc
        self.sig = Signals()

    def run(self):
        lc    = self.lc
        files = find_tga(self.folder)
        if not files:
            self.sig.log.emit(t(lc,'log','none_found'))
            self.sig.done.emit(0,0,[])
            return
        self.sig.log.emit(t(lc,'log','found',n=len(files))+"\n")
        ok=fail=0; errors=[]
        for i,src in enumerate(files):
            self.sig.progress.emit(i+1,len(files))
            if self.out_folder:
                if self.keep_struct:
                    dst=Path(self.out_folder)/src.relative_to(self.folder).with_suffix('.png')
                else:
                    dst=Path(self.out_folder)/src.with_suffix('.png').name
            else:
                dst=src.with_suffix('.png')
            s,err=convert_tga(src,dst,self.remove_bg,self.size_mode,
                               self.conflict,lc,self.sig.log.emit)
            if s: ok+=1
            else: fail+=1; errors.append(err)
        self.sig.done.emit(ok,fail,errors)


# ── Interface gráfica ──────────────────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("TGAImagetoPNG")
        self.setFixedWidth(680)

        saved      = load_settings()
        self._lang = saved.get('lang','pt')
        self._lc   = load_lang(self._lang)

        self._style = saved.get('style', 'Fusion')
        self._load_ui()
        self._retranslate()

        if saved['src'] and os.path.isdir(saved['src']):
            self.txt_src.setText(saved['src'])
        if saved['dst'] and os.path.isdir(saved['dst']):
            self.txt_dst.setText(saved['dst'])
        self._check_state()
        # Restaurar posição da janela
        if saved.get('win_x') and saved.get('win_y'):
            try:
                self.move(int(saved['win_x']), int(saved['win_y']))
            except Exception:
                pass

    def _load_ui(self):
        # Quando empacotado com PyInstaller, os ficheiros 'datas' ficam em sys._MEIPASS
        # Em desenvolvimento ficam na pasta raiz do projeto
        if getattr(sys, 'frozen', False):
            ui_file = Path(sys.executable).parent / 'Data' / 'TGAImagetoPNG.ui'
        else:
            ui_file = _ROOT / 'Data' / 'TGAImagetoPNG.ui'
        logging.debug(f'A carregar UI de: {ui_file} (existe: {ui_file.exists()})')
        if not ui_file.exists():
            raise FileNotFoundError(f'Ficheiro UI nao encontrado: {ui_file}')
        loader  = QUiLoader()
        ui      = loader.load(str(ui_file), self)
        if ui is None:
            raise RuntimeError(f'QUiLoader falhou a carregar: {ui_file}')
        self.setCentralWidget(ui.centralwidget)
        self.setWindowTitle("TGAImagetoPNG")
        self.setFixedWidth(700)

        # Referências aos widgets
        self.txt_src      = ui.txt_src
        self.txt_dst      = ui.txt_dst
        self.btn_src      = ui.btn_src
        self.btn_dst      = ui.btn_dst
        self.lbl_src      = ui.lbl_src
        self.lbl_dst      = ui.lbl_dst
        self.grp_struct   = ui.grp_struct
        self.rb_preserve  = ui.rb_preserve
        self.rb_flat      = ui.rb_flat
        self.lbl_conflict = ui.lbl_conflict
        self.rb_rename    = ui.rb_rename
        self.rb_replace   = ui.rb_replace
        self.grp_size     = ui.grp_size
        self.rb_original  = ui.rb_original
        self.rb_512       = ui.rb_512
        self.rb_256       = ui.rb_256
        self.rb_128       = ui.rb_128
        self.rb_64        = ui.rb_64
        self.rb_32        = ui.rb_32
        self.rb_16        = ui.rb_16
        self.chk_bg       = ui.chk_bg
        self.btn_run      = ui.btn_run
        self.lbl_log      = ui.lbl_log
        self.log          = ui.log
        self.lbl_progress = ui.lbl_progress
        self.progress     = ui.progress

        # Grupos de língua
        self._lang_grp = QButtonGroup(self)
        self._lang_grp.addButton(ui.rb_lang_pt)
        self._lang_grp.addButton(ui.rb_lang_en)
        ui.rb_lang_pt.setProperty('lang_code', 'pt')
        ui.rb_lang_en.setProperty('lang_code', 'en')
        (ui.rb_lang_pt if self._lang == 'pt' else ui.rb_lang_en).setChecked(True)
        ui.rb_lang_pt.toggled.connect(self._change_lang)
        ui.rb_lang_en.toggled.connect(self._change_lang)

        # Grupos de estrutura
        self._struct_grp = QButtonGroup(self)
        self._struct_grp.addButton(self.rb_preserve)
        self._struct_grp.addButton(self.rb_flat)
        self._conflict_grp = QButtonGroup(self)
        self._conflict_grp.addButton(self.rb_rename)
        self._conflict_grp.addButton(self.rb_replace)

        # Grupos de tamanho
        self._size_grp = QButtonGroup(self)
        self._size_rbs = {}
        for key, rb in [
            ('rb_original', self.rb_original), ('rb_512', self.rb_512),
            ('rb_256', self.rb_256), ('rb_128', self.rb_128),
            ('rb_64',  self.rb_64),  ('rb_32',  self.rb_32),
            ('rb_16',  self.rb_16),
        ]:
            rb.setProperty('size_val', key.replace('rb_',''))
            rb.setProperty('lang_key', key)
            self._size_grp.addButton(rb)
            self._size_rbs[key] = rb

        # Estilo — label criado em código, combo vem do .ui
        from PySide6.QtWidgets import QLabel
        self.lbl_style = QLabel(t(self._lc, 'ui', 'lbl_style'))
        self.cmb_style = ui.cmb_style
        self.cmb_style.addItems(QStyleFactory.keys())
        idx = self.cmb_style.findText(self._style, Qt.MatchFixedString)
        if idx >= 0: self.cmb_style.setCurrentIndex(idx)
        self.cmb_style.currentTextChanged.connect(self._change_style)
        # Inserir lbl_style no layout antes do cmb_style
        top_bar = ui.top_bar
        top_bar.insertWidget(0, self.lbl_style)

        # Sinais
        self.txt_src.textChanged.connect(self._check_state)
        self.txt_dst.textChanged.connect(self._check_state)
        self.rb_preserve.toggled.connect(self._check_state)
        self.btn_src.clicked.connect(self._pick_src)
        self.btn_dst.clicked.connect(self._pick_dst)
        self.btn_run.clicked.connect(self._start)

    def _retranslate(self):
        lc = self._lc
        self.lbl_src.setText(t(lc,'ui','lbl_src'))
        self.lbl_dst.setText(t(lc,'ui','lbl_dst'))
        self.grp_struct.setTitle(t(lc,'ui','lbl_struct'))
        self.rb_preserve.setText(t(lc,'ui','rb_preserve'))
        self.rb_flat.setText(t(lc,'ui','rb_flat'))
        self.lbl_conflict.setText(t(lc,'ui','lbl_conflict'))
        self.rb_rename.setText(t(lc,'ui','rb_rename'))
        self.rb_replace.setText(t(lc,'ui','rb_replace'))
        self.grp_size.setTitle(t(lc,'ui','lbl_size'))
        for key, rb in self._size_rbs.items():
            rb.setText(t(lc,'ui',key))
        self.chk_bg.setText(t(lc,'ui','chk_bg'))
        self.btn_run.setText(t(lc,'ui','btn_convert'))
        self.lbl_log.setText(t(lc,'ui','lbl_log'))
        self.txt_src.setPlaceholderText(t(lc,'ui','dlg_src'))
        self.txt_dst.setPlaceholderText(t(lc,'ui','dlg_dst'))
        self.lbl_style.setText(t(lc,'ui','lbl_style'))

    def _change_lang(self):
        for btn in self._lang_grp.buttons():
            if btn.isChecked():
                self._lang = btn.property('lang_code')
                break
        self._lc = load_lang(self._lang)
        self._retranslate()

    def closeEvent(self, event):
        pos = self.pos()
        save_settings(
            self.txt_src.text().strip(),
            self.txt_dst.text().strip(),
            self._lang,
            self._style,
            str(pos.x()),
            str(pos.y()),
        )
        logging.info(f'Janela fechada em pos=({pos.x()},{pos.y()})')
        event.accept()

    def _change_style(self, style_name: str):
        self._style = style_name
        QApplication.setStyle(QStyleFactory.create(style_name))

    def _check_state(self):
        src = self.txt_src.text().strip()
        dst = self.txt_dst.text().strip()
        src_valid = os.path.isdir(src)
        self.btn_run.setEnabled(src_valid)

        struct_disabled = (not dst) or (
            src_valid and os.path.isdir(dst) and
            Path(src).resolve() == Path(dst).resolve()
        )
        self.grp_struct.setEnabled(not struct_disabled)

        conflict_active = (not struct_disabled) and self.rb_preserve.isChecked()
        self.lbl_conflict.setEnabled(conflict_active)
        self.rb_rename.setEnabled(conflict_active)
        self.rb_replace.setEnabled(conflict_active)

    def _pick_src(self):
        d = QFileDialog.getExistingDirectory(self, t(self._lc,'ui','dlg_src'))
        if d: self.txt_src.setText(d)

    def _pick_dst(self):
        d = QFileDialog.getExistingDirectory(self, t(self._lc,'ui','dlg_dst'))
        if d: self.txt_dst.setText(d)

    def _append_log(self, msg, error=False):
        if error:
            self.log.setTextColor(self.log.palette().color(self.log.palette().ColorRole.BrightText))
            self.log.append(f'<span style="color:#f38ba8">{msg}</span>')
        else:
            self.log.append(msg)
        self.log.moveCursor(QTextCursor.End)

    def _on_progress(self, current, total):
        pct = int(current/total*100)
        self.progress.setValue(pct)
        self.lbl_progress.setText(f"{current} / {total}  ({pct}%)")

    def _on_done(self, ok, fail, errors):
        lc = self._lc
        self.progress.setValue(100)
        self._append_log(f"\n{'─'*44}")
        self._append_log(t(lc,'log','done',ok=ok,fail=fail))
        if errors:
            self._append_log(f"\n{'═'*44}", error=True)
            self._append_log(t(lc,'log','errors_title',n=len(errors)), error=True)
            for i,err in enumerate(errors,1):
                self._append_log(f"\n[{i}] {err}", error=True)
            self._append_log('═'*44, error=True)
        self.btn_run.setEnabled(True)

    def _start(self):
        lc      = self._lc
        src     = self.txt_src.text().strip()
        dst_str = self.txt_dst.text().strip()
        if not src or not os.path.isdir(src):
            self._append_log(t(lc,'log','warn_src'))
            return

        conflict = "rename" if self.rb_rename.isChecked() else "replace"
        size_val = "original"
        for btn in self._size_grp.buttons():
            if btn.isChecked():
                size_val = btn.property('size_val'); break

        save_settings(src, dst_str, self._lang, self._style)
        self.log.clear()
        self.progress.setValue(0)
        self.lbl_progress.setText("")
        self.btn_run.setEnabled(False)

        self._worker = Worker(
            folder      = Path(src),
            out_folder  = dst_str if dst_str else None,
            remove_bg   = self.chk_bg.isChecked(),
            keep_struct = self.rb_preserve.isChecked(),
            size_mode   = size_val,
            conflict    = conflict,
            lc          = lc,
        )
        self._worker.sig.log.connect(lambda m: self._append_log(m))
        self._worker.sig.log_err.connect(lambda m: self._append_log(m, error=True))
        self._worker.sig.progress.connect(self._on_progress)
        self._worker.sig.done.connect(self._on_done)
        self._worker.start()


# ── Entrada ───────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("TGAImagetoPNG")
    # Ícone da app (exe e janelas)
    # Quando empacotado, os ícones ficam em sys._MEIPASS/Data/
    from PySide6.QtGui import QIcon
    if getattr(sys, 'frozen', False):
        _icon_base = Path(sys._MEIPASS) / 'Data'
    else:
        _icon_base = Path(__file__).parent / 'Data'
    _icon_path = _icon_base / 'TGAImagetoPNG.ico'
    if not _icon_path.exists():
        _icon_path = _icon_base / 'TGAImagetoPNG.png'
    if _icon_path.exists():
        app.setWindowIcon(QIcon(str(_icon_path)))
        logging.info(f'Ícone carregado: {_icon_path}')
    else:
        logging.warning(f'Ícone não encontrado em: {_icon_base}')
    saved = load_settings()
    app.setStyle(QStyleFactory.create(saved.get('style', 'Fusion')))
    win = MainWindow()
    win.show()
    sys.exit(app.exec())
