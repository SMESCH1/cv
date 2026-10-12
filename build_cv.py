import yaml
from jinja2 import Environment, FileSystemLoader
import os
import re


def md_to_latex(text):
    """Convert Markdown emphasis to LaTeX commands for the .tex templates.

    The shared YAML keeps Markdown syntax (**bold**, *italic*) because the same
    data also feeds the Pandoc/Markdown pipeline. LaTeX does not understand
    Markdown, so without this the asterisks render literally. Only the .tex
    templates apply this filter (via | md2tex); the Markdown templates leave the
    syntax untouched.
    """
    if not isinstance(text, str):
        return text
    text = re.sub(r"\*\*(.+?)\*\*", r"\\textbf{\1}", text)  # **bold**  -> \textbf{}
    text = re.sub(r"\*(.+?)\*", r"\\textit{\1}", text)      # *italic*  -> \textit{}
    return text

# Define paths relative to this script
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(ROOT_DIR, "src", "data")
TEMPLATE_DIR = os.path.join(ROOT_DIR, "src", "templates")
BUILD_DIR = os.path.join(ROOT_DIR, "build")

# Data files
DATA_FILE = os.path.join(DATA_DIR, "cv_data.yaml")
CL_DATA_FILE = os.path.join(DATA_DIR, "cover_letter_data.yaml")

# Markdown templates and outputs
MD_TEMPLATE_FILE = "cv_template.md.j2"
MD_OUT_ES = os.path.join(BUILD_DIR, "es", "CV_Sebastian_Mesch_Henriques.md")
MD_OUT_EN = os.path.join(BUILD_DIR, "en", "CV_Sebastian_Mesch_Henriques_EN.md")

# LaTeX CV templates and outputs
TEX_TEMPLATE_FILE = "cv_template.tex.j2"
TEX_OUT_ES = os.path.join(BUILD_DIR, "es", "CV_Sebastian_Mesch_Henriques.tex")
TEX_OUT_EN = os.path.join(BUILD_DIR, "en", "CV_Sebastian_Mesch_Henriques_EN.tex")

# LaTeX Cover Letter templates and outputs
CL_TEMPLATE_FILE = "cover_letter_template.tex.j2"
CL_OUT_ES = os.path.join(BUILD_DIR, "es", "Cover_Letter_Sebastian_Mesch.tex")
CL_OUT_EN = os.path.join(BUILD_DIR, "en", "Cover_Letter_Sebastian_Mesch_EN.tex")


def _with_suffix(path, suffix):
    if not suffix:
        return path
    base, ext = os.path.splitext(path)
    return f"{base}-{suffix}{ext}"


def build_cvs(data_file=DATA_FILE, suffix="", cv_only=False):
    """Render CV (and cover letter) sources.

    data_file/suffix allow job-specific variants: e.g. a tailored YAML rendered
    to CV_Sebastian_Mesch_Henriques-<suffix>.tex without touching the base CV.
    """
    md_out_es, md_out_en = (_with_suffix(p, suffix) for p in (MD_OUT_ES, MD_OUT_EN))
    tex_out_es, tex_out_en = (_with_suffix(p, suffix) for p in (TEX_OUT_ES, TEX_OUT_EN))

    # Ensure build directories exist
    os.makedirs(os.path.join(BUILD_DIR, "es"), exist_ok=True)
    os.makedirs(os.path.join(BUILD_DIR, "en"), exist_ok=True)

    # Load YAML data
    with open(data_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    with open(CL_DATA_FILE, "r", encoding="utf-8") as f:
        cl_data = yaml.safe_load(f)

    # Pre-render paragraphs in cover letter to resolve internal {{ variables }}
    from jinja2 import Template
    for lang in ['en', 'es']:
        cl_data['paragraphs'][lang] = [
            Template(p).render(position=cl_data['position'], company=cl_data['company'])
            for p in cl_data['paragraphs'][lang]
        ]

    # Set up Jinja2 environment (load templates from the templates directory)
    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR))
    env.filters["md2tex"] = md_to_latex  # Markdown emphasis -> LaTeX (used only in .tex templates)

    # Optional render scope declared in the YAML, e.g. render: {formats: [md], langs: [en]}
    # for an English, ATS-only variant. Defaults to everything, as for the base CV.
    render = data.get("render", {})
    formats = render.get("formats", ["md", "tex"])
    langs = render.get("langs", ["es", "en"])
    lang_names = {"es": "Spanish", "en": "English"}

    # ---------------- MARKDOWN ----------------
    if "md" in formats:
        md_template = env.get_template(MD_TEMPLATE_FILE)
        for lang, out in (("es", md_out_es), ("en", md_out_en)):
            if lang not in langs:
                continue
            with open(out, "w", encoding="utf-8") as f:
                f.write(md_template.render(lang=lang, root_dir=ROOT_DIR, **data))
            print(f"OK Generated {lang_names[lang]} Markdown CV: {out}")

    # ---------------- LATEX CV ----------------
    if "tex" in formats:
        tex_template = env.get_template(TEX_TEMPLATE_FILE)
        for lang, out in (("es", tex_out_es), ("en", tex_out_en)):
            if lang not in langs:
                continue
            with open(out, "w", encoding="utf-8") as f:
                f.write(tex_template.render(lang=lang, root_dir=ROOT_DIR, **data))
            print(f"OK Generated {lang_names[lang]} LaTeX CV: {out}")

    if cv_only:
        return

    # ---------------- LATEX COVER LETTER ----------------
    cl_template = env.get_template(CL_TEMPLATE_FILE)

    # Render Spanish Cover Letter
    cl_es = cl_template.render(lang="es", root_dir=ROOT_DIR, cv=data, cl=cl_data)
    with open(CL_OUT_ES, "w", encoding="utf-8") as f:
        f.write(cl_es)
    print(f"OK Generated Spanish LaTeX Cover Letter: {CL_OUT_ES}")

    # Render English Cover Letter
    cl_en = cl_template.render(lang="en", root_dir=ROOT_DIR, cv=data, cl=cl_data)
    with open(CL_OUT_EN, "w", encoding="utf-8") as f:
        f.write(cl_en)
    print(f"OK Generated English LaTeX Cover Letter: {CL_OUT_EN}")

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Render CV sources from YAML.")
    parser.add_argument("--data", default=DATA_FILE, help="CV YAML file (default: src/data/cv_data.yaml)")
    parser.add_argument("--suffix", default="", help="Suffix for output names, e.g. 'udesa' -> CV_...-udesa.tex")
    args = parser.parse_args()
    # Variants (with --suffix) only render the CV; the cover letter stays tied to the base data
    build_cvs(data_file=args.data, suffix=args.suffix, cv_only=bool(args.suffix))
