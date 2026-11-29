import base64
from pathlib import Path

from selenium import webdriver
from selenium.webdriver.common.print_page_options import PrintOptions
from selenium.webdriver.firefox.options import Options


def render_html_to_pdf(html_path: Path, pdf_path: Path) -> None:
    opts = Options()
    opts.add_argument("-headless")
    driver = webdriver.Firefox(options=opts)
    try:
        driver.get(html_path.resolve().as_uri())
        print_opts = PrintOptions()
        print_opts.page_width = 21.0
        print_opts.page_height = 29.7
        print_opts.margin_top = 1.2
        print_opts.margin_bottom = 1.4
        print_opts.margin_left = 1.3
        print_opts.margin_right = 1.3
        print_opts.background = True
        pdf_b64 = driver.print_page(print_opts)
        pdf_path.write_bytes(base64.b64decode(pdf_b64))
    finally:
        driver.quit()


if __name__ == "__main__":
    docs_dir = Path(__file__).resolve().parent.parent / "docs"
    render_html_to_pdf(
        docs_dir / "Lab_6_Project_Report.html",
        docs_dir / "Lab_6_Project_Report.pdf",
    )
    print("Generated", docs_dir / "Lab_6_Project_Report.pdf")
