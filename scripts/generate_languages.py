#!/usr/bin/env python3
"""Gera um SVG com a composição de linguagens dos repositórios pessoais."""
import json
import os
import sys
from collections import Counter
from html import escape
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, quote
from urllib.request import Request, urlopen

OWNER = "duhnascimento1"
OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "languages.svg"
COLORS = {
    "Python": "#3572A5", "TypeScript": "#3178C6", "JavaScript": "#F1E05A",
    "Java": "#B07219", "PLSQL": "#DAD8D8", "PL/SQL": "#DAD8D8",
    "PLpgSQL": "#A78BFA", "SQL": "#C084FC", "HTML": "#E34C26",
    "CSS": "#818CF8", "Jupyter Notebook": "#F59E0B", "Shell": "#A3E635",
    "Kotlin": "#A78BFA", "Dart": "#22D3EE", "C#": "#A3E635",
    "C++": "#F472B6", "C": "#94A3B8", "Go": "#38BDF8",
    "Rust": "#FB923C", "TSQL": "#C084FC", "Dockerfile": "#38BDF8",
    "PowerShell": "#60A5FA", "SCSS": "#F472B6", "Vue": "#34D399"
}
FALLBACK = ["#34D399", "#F472B6", "#22D3EE", "#FBBF24", "#A78BFA", "#94A3B8"]


def github(path, token, params=None):
    url = "https://api.github.com" + path
    if params:
        url += "?" + urlencode(params)
    request = Request(url, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "duhnascimento1-profile-languages",
    })
    try:
        with urlopen(request, timeout=30) as response:
            return json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"API do GitHub retornou HTTP {exc.code}. Verifique o token, as permissões ou os limites da API.") from None
    except (URLError, TimeoutError):
        raise RuntimeError("Não foi possível consultar a API do GitHub.") from None


def collect(token, include_forks=False):
    totals = Counter()
    page = 1
    while True:
        repos = github("/user/repos", token, {
            "affiliation": "owner", "visibility": "all",
            "per_page": 100, "page": page,
        })
        if not isinstance(repos, list):
            raise RuntimeError("Resposta inesperada ao listar repositórios.")
        for repo in repos:
            if repo["owner"]["login"].lower() != OWNER.lower():
                continue
            # Exclui o perfil: README, SVGs e scripts do próprio card não
            # devem interferir na composição de linguagens dos projetos.
            if repo["name"].lower() == OWNER.lower():
                continue
            if repo.get("fork") and not include_forks:
                continue
            namespace = quote(repo["owner"]["login"], safe="")
            name = quote(repo["name"], safe="")
            languages = github(f"/repos/{namespace}/{name}/languages", token)
            if not isinstance(languages, dict) or any(
                not isinstance(v, int) or v < 0 for v in languages.values()
            ):
                raise RuntimeError("Resposta inesperada ao consultar linguagens.")
            totals.update({k: v for k, v in languages.items() if v > 0})
        if len(repos) < 100:
            break
        page += 1
    return totals


def format_pct(part, total):
    percent = part * 100 / total
    return "< 0,1%" if percent < 0.1 else f"{percent:.1f}%".replace(".", ",")


def render(totals):
    entries = sorted(((name, value) for name, value in totals.items() if value > 0),
                     key=lambda item: (-item[1], item[0].casefold()))
    total = sum(value for _, value in entries)
    w = 760
    rows = (len(entries) + 1) // 2
    h = 158 + max(rows, 2) * 32
    svg = [f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title description">
<title id="title">Linguagens mais utilizadas</title>
<desc id="description">Composição por bytes de código nos repositórios pessoais autorizados do GitHub.</desc>
<defs>
  <clipPath id="bar"><rect x="25" y="63" width="710" height="10" rx="5"/></clipPath>
</defs>
<rect x="1" y="1" width="758" height="{h-2}" rx="9" fill="#0B142B" stroke="#465475"/>
<g font-family="DejaVu Sans, Verdana, sans-serif">
<text x="25" y="40" font-size="19" font-weight="700" fill="#00BFFF">Linguagens mais utilizadas</text>"""]
    if total:
        svg.append('<rect x="25" y="63" width="710" height="10" rx="5" fill="#252B40"/>')
        svg.append('<g clip-path="url(#bar)">')
        x = 25.0
        for i, (name, value) in enumerate(entries):
            color = COLORS.get(name, FALLBACK[i % len(FALLBACK)])
            width = 710 * value / total
            svg.append(f'<rect x="{x:.5f}" y="63" width="{width:.5f}" height="10" fill="{color}"/>')
            x += width
        svg.append('</g>')
        for i, (name, value) in enumerate(entries):
            x = 25 + (i % 2) * 362
            y = 103 + (i // 2) * 32
            color = COLORS.get(name, FALLBACK[i % len(FALLBACK)])
            label = "PL/SQL" if name == "PLSQL" else (name if len(name) <= 25 else name[:22] + "…")
            pct = escape(format_pct(value, total))
            svg.append(f'<circle cx="{x+5}" cy="{y-4}" r="5" fill="{color}"/>')
            svg.append(f'<text x="{x+18}" y="{y}" font-size="14" fill="#E6EDF3">{escape(label)} ({pct})</text>')
    else:
        svg.append('<text x="380" y="100" text-anchor="middle" font-size="15" fill="#D7DDF0">Aguardando a primeira atualização</text>')
        svg.append('<text x="380" y="124" text-anchor="middle" font-size="12" fill="#A7B2C9">Os percentuais serão calculados pela API do GitHub.</text>')
    svg.append(f'<line x1="25" y1="{h-66}" x2="735" y2="{h-66}" stroke="#29364D"/>')
    # Ícone de atualização em vetor, sem depender de fontes de emoji.
    svg.append(f'<g transform="translate(232,{h-38})" fill="none" stroke="#39FF14" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M-5 -1a5 5 0 0 1 9 -3l2 2m0 -5v5H1 M5 1a5 5 0 0 1 -9 3l-2 -2m0 5v-5h5"/></g>')
    svg.append(f'<text x="248" y="{h-33}" font-size="13" fill="#CCD6E8">Atualização automática via GitHub Actions</text>')
    svg.append('</g></svg>')
    return "\n".join(svg) + "\n"


def main():
    token = os.environ.get("LANGUAGES_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Configure o secret LANGUAGES_TOKEN antes de executar o workflow.")
    totals = collect(token, os.getenv("INCLUDE_FORKS", "false").lower() == "true")
    if not totals:
        raise RuntimeError("Nenhuma linguagem encontrada. Verifique os repositórios autorizados no token.")
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(render(totals), encoding="utf-8")
    print("Card de linguagens atualizado com sucesso.")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        sys.exit(1)
