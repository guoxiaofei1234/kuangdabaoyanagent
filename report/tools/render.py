# -*- coding: utf-8 -*-
"""把 figs_* 中的 SVG 渲染为 PNG（Playwright + Edge，2x）。

    .venv\\Scripts\\python.exe report\\tools\\render.py
输出：report/figs/*.png
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent))

import figs_a
import figs_b
import figs_c
import figs_d

OUT = Path(__file__).resolve().parent.parent / "figs"
OUT.mkdir(parents=True, exist_ok=True)

FIGURES = {
    "fig01_process_model": figs_a.fig_process,
    "fig02_dfd_top": figs_a.fig_dfd_top,
    "fig03_dfd_level0": figs_a.fig_dfd0,
    "fig04_dfd_level1_agent": figs_a.fig_dfd_agent,
    "fig05_dfd_level1_check": figs_a.fig_dfd_check,
    "fig06_erd": figs_b.fig_erd,
    "fig07_sc": figs_b.fig_sc,
    "fig08_flow_eligibility": figs_b.fig_flow_eligibility,
    "fig09_ns_rank": figs_b.fig_ns_rank,
    "fig10_usecase": figs_c.fig_usecase,
    "fig11_activity": figs_c.fig_activity,
    "fig12_domain_class": figs_c.fig_domain_class,
    "fig13_package": figs_c.fig_package,
    "fig14_design_class": figs_c.fig_design_class,
    "fig15_seq_policy": figs_d.fig_seq_policy,
    "fig16_seq_review": figs_d.fig_seq_review,
    "fig17_seq_file": figs_d.fig_seq_file,
    "fig18_state": figs_d.fig_state,
}


def main(only: str = "") -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge", headless=True)
        ctx = browser.new_context(viewport={"width": 1600, "height": 1200}, device_scale_factor=2)
        page = ctx.new_page()
        for name, fn in FIGURES.items():
            if only and only not in name:
                continue
            body = fn()
            page.set_content(
                f'<!doctype html><html><head><meta charset="utf-8"></head>'
                f'<body style="margin:0;background:#fff">{body}</body></html>')
            page.wait_for_timeout(150)
            path = OUT / f"{name}.png"
            page.locator("svg").screenshot(path=str(path))
            print(f"[fig] {path.name}")
        ctx.close()
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
