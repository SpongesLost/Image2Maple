import subprocess
from xml.etree import ElementTree as ET
import tkinter as tk
from tkinter import messagebox
import os
import logging
import tempfile
import re

def ask_yes_no(title, text):
    root = tk.Tk()
    root.withdraw()
    root.attributes('-topmost', True)
    answer = messagebox.askyesno(title, text, parent=root)
    root.destroy()
    return answer

def repair_mathml(mathml_str: str) -> str:
    mathml = re.sub(r'<m[io]>(?:&middot;|&#x0*B7;|\u00B7|\u22C5|&sdot;)</m[io]>', '<mo>&sdot;</mo>', mathml_str)
    mathml = re.sub(r'<m[io]>(?:&times;|&#x0*D7;|\u00D7)</m[io]>', '<mo>&times;</mo>', mathml)

    # \:dx  ->  Maple's differential d (ask first, since d·x is also possible)
    diff = r'(?:<mspace width="0.222em" />)?<mi>d</mi>(?=<mi>([^<]+)</mi>)'
    example = re.search(diff, mathml)
    if example is not None:
        if ask_yes_no("Differential",
                               f"Found the letter d before a variable, e.g. 'd{example.group(1)}'. "
                               "Replace with Maple's differential d?"):
            mathml = re.sub(diff, '<mrow><mo>&DifferentialD;</mo></mrow>', mathml)

    # \left. … \right|_a^b  ->  the expression, then a bar with limits
    mathml = re.sub(
        r'<msubsup><mrow><mo stretchy="true" fence="true" form="prefix" />(.*?)'
        r'<mo stretchy="true" fence="true" form="postfix">(&#x0*7C;|\|)</mo></mrow>',
        r'\1<msubsup><mo>&#x0007C;</mo>', mathml)
    
    return mathml

def latex_to_mathml(latex, maple_exe, raw: bool = False) -> str:
    cmd = latex.replace('"', '\"')
    cmd = cmd.replace('\\', '\\\\')
    script = f'L:="{cmd}":; MathML:-FromLatex(L); quit;'
    with tempfile.NamedTemporaryFile('w+', suffix='.mpl', delete=False) as f:
        f.write(script)
    proc = subprocess.run([maple_exe, '-q', f.name], capture_output=True, text=True, creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
    os.unlink(f.name)
    if proc.returncode or '<math' not in proc.stdout:
        logging.error(proc.stderr)
        raise RuntimeError('Maple conversion failed')
    out = proc.stdout
    if raw:
        return out[out.find('<math'):out.rfind('</math>') + 7]
    else:
        return repair_mathml(out[out.find('<math'):out.rfind('</math>') + 7])
