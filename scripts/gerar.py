import json, os, re, time, urllib.request
from html import escape

MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
SANS = "-apple-system,BlinkMacSystemFont,'Segoe UI',Helvetica,Arial,sans-serif"
CORES = {"Java": "#7c3aed", "Python": "#d63a9b", "C++": "#fbcfe8"}
EXTRAS = ["#a78bfa", "#f472b6", "#c4b5fd"]
IGNORAR = set()

ESCALA_CALENDARIO = ["#21262d", "#581c87", "#86198f", "#db2777", "#f472b6"]

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection {
    contributionCalendar {
      totalContributions
      weeks { contributionDays { contributionCount } }
    }
  }
  repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
    nodes { languages(first: 20) { edges { size node { name } } } } } } }"""

def buscar():
    token = os.environ.get("GH_TOKEN") or os.environ["GITHUB_TOKEN"]
    corpo = json.dumps({"query": QUERY, "variables": {"login": os.environ["GITHUB_REPOSITORY_OWNER"]}})
    req = urllib.request.Request("https://api.github.com/graphql", corpo.encode(),
                                 {"Authorization": "bearer " + token})
    with urllib.request.urlopen(req) as r:
        resposta = json.load(r)
    if "errors" in resposta:
        raise SystemExit(resposta["errors"])
    return resposta["data"]["user"]

def moldura(altura, rotulo, miolo):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="766" height="{altura}" viewBox="0 0 766 {altura}" role="img" aria-label="{escape(rotulo)}">\n'
            f'<rect x="0.5" y="0.5" width="765" height="{altura-1}" rx="6" fill="#161b22" stroke="#30363d"/>\n{miolo}</svg>\n')

def terminal(texto):
    linhas = texto.rstrip().splitlines()
    s = f'<g font-family="{MONO}" font-size="13" fill="#e6edf3" xml:space="preserve">\n'
    for i, linha in enumerate(linhas):
        y = 32 + 22 * i
        if linha.startswith("$ "):
            s += f'<text x="16" y="{y}"><tspan fill="#f472b6">denyse@freitas:~$</tspan> {escape(linha[2:])}</text>\n'
        else:
            cor = "#e6edf3" if linha.startswith(">") else "#c4b5fd"
            s += f'<text x="16" y="{y}" fill="{cor}">{escape(linha)}</text>\n'
    return moldura(22 * len(linhas) + 32, texto, s + "</g>\n")

def linguagens(user):
    tamanhos = {}
    for repo in user["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            nome = e["node"]["name"]
            if nome not in IGNORAR:
                tamanhos[nome] = tamanhos.get(nome, 0) + e["size"]
    top = sorted(tamanhos.items(), key=lambda t: -t[1])[:5]
    total = sum(v for _, v in top) or 1
    s = (f'<g font-family="{SANS}" font-size="13" fill="#8b949e">'
         '<text x="21" y="36" font-weight="700" fill="#f472b6">Principais linguagens</text>'
         '<text x="745" y="36" text-anchor="end">% código</text></g>\n'
         '<clipPath id="barra"><rect x="21" y="52" width="724" height="8" rx="4"/></clipPath>\n')
    x, lista, extras = 21, "", iter(EXTRAS * 2)
    for i, (nome, v) in enumerate(top):
        cor = CORES.get(nome) or next(extras)
        largura, y = 724 * v / total, 89 + 24 * i
        pct = f"{100 * v / total:.1f}".replace(".", ",") + "%"
        s += f'<rect x="{x:.1f}" y="52" width="{largura:.1f}" height="8" fill="{cor}" clip-path="url(#barra)"/>\n'
        x += largura
        lista += (f'<circle cx="26" cy="{y-5}" r="5" fill="{cor}"/><text x="39" y="{y}">{escape(nome)}</text>'
                  f'<text x="745" y="{y}" text-anchor="end" fill="#8b949e">{pct}</text>\n')
    fim = 89 + 24 * len(top)
    s += f'<g font-family="{MONO}" font-size="13" fill="#e6edf3">\n{lista}</g>\n'
    return moldura(fim + 12, "Principais linguagens", s)

def contribuicoes(user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    semanas = cal["weeks"][-52:]
    max_dia = max((d["contributionCount"] for w in semanas for d in w["contributionDays"]), default=1) or 1

    s = (f'<g font-family="{SANS}" font-size="13" fill="#8b949e">'
         f'<text x="21" y="36" font-weight="700" fill="#f472b6">{total} contribuições no último ano</text>'
         f'<text x="745" y="36" text-anchor="end">atividade diária</text></g>\n')

    passo_x = 724 / len(semanas)
    tam = 10.5
    for col, semana in enumerate(semanas):
        for lin, dia in enumerate(semana["contributionDays"]):
            qtd = dia["contributionCount"]
            if qtd == 0:
                cor = ESCALA_CALENDARIO[0]
            else:
                nivel = min(4, 1 + int(3.99 * qtd / max_dia))
                cor = ESCALA_CALENDARIO[nivel]
            x = 21 + col * passo_x
            y = 54 + lin * 14
            s += f'<rect x="{x:.1f}" y="{y}" width="{tam}" height="{tam}" rx="2.5" fill="{cor}"/>\n'

    s += f'<g font-family="{SANS}" font-size="11" fill="#8b949e"><text x="642" y="168" text-anchor="end">Menos</text>'
    for idx, cor in enumerate(ESCALA_CALENDARIO):
        s += f'<rect x="{648 + idx * 14}" y="159" width="10" height="10" rx="2" fill="{cor}"/>'
    s += '<text x="722" y="168">Mais</text></g>\n'

    return moldura(184, f"{total} contribuições no último ano", s)

def atualizar_cache_readme(nomes_arquivos, caminho_readme="README.md"):
    if not os.path.exists(caminho_readme):
        return
    with open(caminho_readme, "r", encoding="utf-8") as f:
        conteudo = f.read()

    timestamp = int(time.time())
    novo_conteudo = conteudo
    for nome in nomes_arquivos:
        novo_conteudo = re.sub(
            rf"({re.escape(nome)})(\?v=\d+)?",
            rf"\1?v={timestamp}",
            novo_conteudo,
        )

    if novo_conteudo != conteudo:
        with open(caminho_readme, "w", encoding="utf-8") as f:
            f.write(novo_conteudo)

if __name__ == "__main__":
    with open("scripts/terminal.txt", encoding="utf-8") as f:
        texto = f.read()
    u = buscar()
    saidas = [
        ("assets/terminal.svg", terminal(texto)),
        ("assets/linguagens.svg", linguagens(u)),
        ("assets/contribuicoes.svg", contribuicoes(u)),
    ]
    for nome, svg in saidas:
        with open(nome, "w", encoding="utf-8") as f:
            f.write(svg)

    atualizar_cache_readme([nome for nome, _ in saidas])
