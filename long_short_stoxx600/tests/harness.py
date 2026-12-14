import json, io, os, contextlib, sys
import matplotlib; matplotlib.use("Agg")
import nbformat

def run_nb_code(path_nb, data_dir, overrides="", quiet=True):
    """Exécute les cellules code du notebook dans un namespace, avec DATA_DIR=data_dir ; retourne le namespace."""
    nb = nbformat.read(path_nb, as_version=4)
    ns = {"__name__": "__main__"}
    cwd = os.getcwd()
    codes = [c.source for c in nb.cells if c.cell_type == "code"]
    codes[0] = codes[0].replace('DATA_DIR     = "."', f'DATA_DIR     = r"{data_dir}"')
    codes[0] += "\nRUN_SEARCH = False\n" + overrides
    buf = io.StringIO()
    try:
        with (contextlib.redirect_stdout(buf) if quiet else contextlib.nullcontext()):
            os.chdir(data_dir if os.path.isdir(data_dir) else cwd)
            for src in codes:
                exec(compile(src, "<cell>", "exec"), ns)
    finally:
        os.chdir(cwd)
    ns["_stdout"] = buf.getvalue()
    return ns
