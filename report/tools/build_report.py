# -*- coding: utf-8 -*-
"""生成《软件工程》课程结业报告 DOCX。

    .venv\\Scripts\\python.exe report\\tools\\build_report.py
输出：report/矿大升学指导与推免服务平台-软件工程结业报告.docx
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import content1
import content2
import content3
from docx_helpers import Report

ROOT = Path(__file__).resolve().parent.parent


def main():
    report = Report(ROOT / "figs", ROOT / "shots")
    content1.cover(report)
    content1.abstract(report)
    content1.toc(report)
    content1.chapter1(report)
    content1.chapter2(report)
    content1.chapter3(report)
    content2.chapter4(report)
    content2.chapter5(report)
    content3.chapter6(report)
    content3.chapter7(report)
    content3.chapter8(report)
    content3.chapter9(report)
    content3.appendix(report)
    report.footer_page_number()
    out = ROOT / "矿大升学指导与推免服务平台-软件工程结业报告.docx"
    report.save(out)
    print("已生成：", out)
    print("图号统计：", report.fig_no, " 表号统计：", report.tbl_no)


if __name__ == "__main__":
    main()
