"""SAVEgitHUB: confere todos os repositorios do dono e monta o relatorio do dia.

So le. A unica escrita e o aviso (issue) no proprio repositorio do SAVEgitHUB.
Nada pessoal fica no codigo: o dono vem do ambiente e as opcoes do config.json.
"""
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com"
FUSO = timezone(timedelta(hours=-3))
IDIOMA = "pt"
TITULO = "Arruma casa"
DIAS_PARADO = 60
NIVEIS = ("simples", "bronze", "prata", "ouro")
# Metas conhecidas pela comunidade: o GitHub não publica a tabela.
# (nome, chave, metas, como avançar)
MEDALHAS = (
    ("Pull Shark", "pedidos", (2, 16, 128, 1024), "cada melhoria em um pedido próprio fundido no principal"),
    ("Pair Extraordinaire", "parceria", (1, 10, 24, 48), "pedido fundido com commit feito em dupla (Co-authored-by)"),
    ("Galaxy Brain", "respostas", (2, 8, 16, 32), "responder em Discussions e ter a resposta marcada"),
    ("Starstruck", "estrelas", (16, 128, 512, 4096), "um projeto público útil, com README claro, que ganhe estrelas"),
)
EN = {
    'simples': 'base',
    'prata': 'silver',
    'ouro': 'gold',
    'cada melhoria em um pedido próprio fundido no principal': 'ship each improvement in its own merged pull request',
    'pedido fundido com commit feito em dupla (Co-authored-by)': 'merge a pull request with a co-authored commit',
    'responder em Discussions e ter a resposta marcada': 'answer in Discussions and get the answer accepted',
    'um projeto público útil, com README claro, que ganhe estrelas': 'a useful public project with a clear README that earns stars',
    'Arruma casa': 'Tidy up',
    'automação quebrada: [%s](%s)': 'broken workflow: [%s](%s)',
    'quase vazio: vale arquivar?': 'almost empty: archive it?',
    'público e sem licença': 'public without a license',
    'sem descrição': 'no description',
    'parado há %d dias': 'no activity for %d days',
    '%d aviso(s) ou pedido(s) aberto(s)': '%d open issue(s) or pull request(s)',
    'não conferi (%s)': 'not checked (%s)',
    'vazia': 'empty',
    'sem data': 'no date',
    '## Medalhas': '## Achievements',
    '| Medalha | Hoje | Total | Próximo nível | Como avançar |': '| Achievement | Today | Total | Next tier | How to get there |',
    'não conferi': 'not checked',
    'faltam %d para %s (%d)': '%d to go for %s (%d)',
    'completa': 'complete',
    'Já conquistadas (nível único): %s.': 'Already earned (single tier): %s.',
    'Metas conhecidas pela comunidade. Starstruck conta o seu projeto com mais estrelas.': 'Tiers as known by the community. Starstruck counts your most starred project.',
    'site': 'website',
    'conversas': 'discussions',
    '## Suas ferramentas': '## Your projects',
    '| Projeto | O que é | Linguagem | Automações | Versão | Também usa |': '| Project | What it is | Language | Workflows | Release | Also uses |',
    ' (privado)': ' (private)',
    '@%s, relatório de %s (%s).': '@%s, report for %s (%s).',
    '%d/%m/%Y %H:%M': '%Y-%m-%d %H:%M',
    '%d/%m/%Y': '%Y-%m-%d',
    '**%d repositórios conferidos, %d com algo quebrado.**': '**%d repositories checked, %d with something broken.**',
    '⚠️ Sem a chave `SAVE_TOKEN`: os repositórios **privados não foram conferidos**.': '⚠️ No `SAVE_TOKEN` key: **private repositories were not checked**.',
    'Pedidos fundidos no total, em qualquer ramo: %d%s.': 'Merged pull requests in total, any branch: %d%s.',
    ' (só repositórios públicos)': ' (public repositories only)',
    'Quebrado': 'Broken',
    'Arrumar': 'To fix',
    'Sugestões': 'Suggestions',
    'Nada.': 'Nothing.',
    '## Prova semanal': '## Weekly proof',
    'Este repositório é público. Deixe-o privado antes de usar a chave.': 'This repository is public. Make it private before using the key.',
    'não conferi as automações (%s)': 'workflows not checked (%s)',
    'Aviso publicado:': 'Report published:',
}


def t(texto):
    """O texto no idioma do config.json."""
    return EN.get(texto, texto) if IDIOMA == "en" else texto


def ajustar(config):
    global IDIOMA, FUSO
    IDIOMA = config.get("idioma", "pt")
    FUSO = timezone(timedelta(hours=config.get("fuso", -3)))


def nome_do_fuso():
    horas = int(FUSO.utcoffset(None).total_seconds() // 3600)
    if horas == -3 and IDIOMA != "en":
        return "horário de Brasília"
    return "UTC%+d" % horas


class Falha(Exception):
    def __init__(self, codigo, caminho):
        super().__init__("%s em %s" % (codigo, caminho))
        self.codigo = codigo


def chamar(caminho, token, dados=None, metodo=None):
    pedido = urllib.request.Request(
        API + caminho,
        data=json.dumps(dados).encode() if dados is not None else None,
        method=metodo,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "SAVEgitHUB"},
    )
    if token:
        pedido.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(pedido, timeout=30) as resposta:
            return json.load(resposta)
    except urllib.error.HTTPError as erro:
        raise Falha(erro.code, caminho.split("?")[0])
    except urllib.error.URLError as erro:
        raise Falha(erro.reason, caminho.split("?")[0])


def listar_repos(dono, token, com_chave):
    if com_chave:
        base = "/user/repos?affiliation=owner&per_page=100&page=%d"
    else:
        base = "/users/" + dono + "/repos?per_page=100&page=%d"
    repos, pagina = [], 1
    while True:
        lote = chamar(base % pagina, token)
        repos += [r for r in lote if r["owner"]["login"].lower() == dono.lower()]
        if len(lote) < 100:
            return repos
        pagina += 1


def ultimas_falhas(execucoes):
    """Das execucoes (mais nova primeiro), as automacoes cuja ultima rodada concluida falhou."""
    vistas, falhas = set(), []
    for execucao in execucoes:
        nome = execucao["name"]
        # O mesmo arquivo pode aparecer com dois nomes: vale o numero da automacao.
        chave = execucao.get("workflow_id", nome)
        if chave in vistas or execucao["conclusion"] in (None, "cancelled", "skipped"):
            continue
        vistas.add(chave)
        if execucao["conclusion"] in ("failure", "timed_out", "startup_failure"):
            falhas.append((nome, execucao["html_url"]))
    return falhas


def problemas_do_repo(repo, falhas, agora):
    """Lista (gravidade, texto). Gravidade 1 = quebrado, 2 = arrumar, 3 = sugestao."""
    achados = [(1, t("automação quebrada: [%s](%s)") % f) for f in falhas]
    if repo.get("archived") or repo.get("fork"):
        return achados
    if repo.get("size", 0) <= 1:
        achados.append((3, t("quase vazio: vale arquivar?")))
    if not repo.get("private") and not repo.get("license"):
        achados.append((2, t("público e sem licença")))
    if not repo.get("description"):
        achados.append((2, t("sem descrição")))
    empurrado = datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
    dias = (agora - empurrado).days
    if dias > DIAS_PARADO:
        achados.append((3, t("parado há %d dias") % dias))
    if repo.get("open_issues_count"):
        achados.append((3, t("%d aviso(s) ou pedido(s) aberto(s)") % repo["open_issues_count"]))
    return achados


def prova(dono, nome, token):
    try:
        arquivo = chamar("/repos/%s/%s/contents/provas/ULTIMA.md?ref=prova-semanal" % (dono, nome), token)
    except Falha as erro:
        return t("não conferi (%s)") % erro.codigo
    linhas = base64.b64decode(arquivo["content"]).decode("utf-8", "replace").splitlines()
    titulo = linhas[0].lstrip("# ").strip() if linhas else t("vazia")
    data = next((l for l in linhas if l.startswith("Data:")), t("sem data"))
    return "%s. %s" % (titulo, data)


def pontos(dono, token, agora):
    consulta = "is:pr is:merged author:" + dono
    saida = []
    for extra in ("", " base:main"):
        q = urllib.parse.quote(consulta + extra)
        saida.append(chamar("/search/issues?per_page=1&q=" + q, token)["total_count"])
    # Zero quase sempre quer dizer que a busca nao enxergou os repositorios.
    if not all(saida):
        return None
    inicio = agora.astimezone(FUSO).replace(hour=0, minute=0, second=0, microsecond=0).isoformat()
    q = urllib.parse.quote("%s base:main merged:>=%s" % (consulta, inicio))
    saida.append(chamar("/search/issues?per_page=1&q=" + q, token)["total_count"])
    return saida


def respostas_aceitas(dono, token):
    consulta = "query($d:String!){user(login:$d){repositoryDiscussionComments(onlyAnswers:true){totalCount}}}"
    try:
        dados = chamar("/graphql", token, {"query": consulta, "variables": {"d": dono}})
        return dados["data"]["user"]["repositoryDiscussionComments"]["totalCount"]
    except (Falha, KeyError, TypeError):
        return None


def quadro_medalhas(contagem, respostas, estrelas, ja_tenho):
    total = {"pedidos": contagem[1] if contagem else None, "respostas": respostas, "estrelas": estrelas}
    hoje = {"pedidos": contagem[2] if contagem else None}
    linhas = [t("## Medalhas"), "",
              t("| Medalha | Hoje | Total | Próximo nível | Como avançar |"),
              "|---|---|---|---|---|"]
    for nome, chave, metas, como in MEDALHAS:
        n = total.get(chave)
        if n is None:
            falta = t("não conferi")
        else:
            falta = next((t("faltam %d para %s (%d)") % (meta - n, t(nivel), meta)
                          for nivel, meta in zip(NIVEIS, metas) if n < meta), t("completa"))
        dia = hoje.get(chave)
        linhas.append("| %s | %s | %s | %s | %s |" % (
            nome, "-" if dia is None else "+%d" % dia, "-" if n is None else n, falta, t(como)))
    if ja_tenho:
        linhas += ["", t("Já conquistadas (nível único): %s.") % ", ".join(ja_tenho)]
    linhas += ["", t("Metas conhecidas pela comunidade. Starstruck conta o seu projeto com mais estrelas.")]
    return linhas


def ferramenta(dono, repo, token):
    """O que o projeto é e que recursos do GitHub ele usa."""
    base = "/repos/%s/%s" % (dono, repo["name"])
    try:
        fluxos = chamar(base + "/actions/workflows?per_page=100", token)["workflows"]
        automacoes = ", ".join(f["name"] for f in fluxos if f["state"] == "active") or "-"
    except Falha:
        automacoes = t("não conferi")
    try:
        versao = chamar(base + "/releases/latest", token)["tag_name"]
    except Falha as erro:
        versao = "-" if erro.codigo == 404 else t("não conferi")
    usa = [t(nome) for nome, campo in (("site", "has_pages"), ("conversas", "has_discussions")) if repo.get(campo)]
    return {"nome": repo["name"], "privado": repo.get("private"), "o_que": repo.get("description") or "-",
            "linguagem": repo.get("language") or "-", "automacoes": automacoes, "versao": versao,
            "usa": ", ".join(usa) or "-"}


def quadro_ferramentas(ferramentas):
    linhas = [t("## Suas ferramentas"), "",
              t("| Projeto | O que é | Linguagem | Automações | Versão | Também usa |"),
              "|---|---|---|---|---|---|"]
    for f in ferramentas:
        celulas = [f["nome"] + (t(" (privado)") if f["privado"] else "")]
        celulas += [f[c] for c in ("o_que", "linguagem", "automacoes", "versao", "usa")]
        linhas.append("| %s |" % " | ".join(" ".join(c.split()).replace("|", "/") for c in celulas))
    return linhas


def montar(dono, repos, resultados, provas, contagem, com_chave, agora, respostas=None, ja_tenho=(), ferramentas=()):
    local = agora.astimezone(FUSO)
    quebrados = sum(1 for _, a in resultados if any(g == 1 for g, _ in a))
    linhas = [
        t("@%s, relatório de %s (%s).") % (dono, local.strftime(t("%d/%m/%Y %H:%M")), nome_do_fuso()),
        "",
        t("**%d repositórios conferidos, %d com algo quebrado.**") % (len(repos), quebrados),
    ]
    if not com_chave:
        linhas += ["", t("⚠️ Sem a chave `SAVE_TOKEN`: os repositórios **privados não foram conferidos**.")]
    estrelas = max((r.get("stargazers_count", 0) for r in repos if not r.get("fork")), default=0)
    linhas += [""] + quadro_medalhas(contagem, respostas, estrelas, ja_tenho)
    if contagem:
        linhas += ["", t("Pedidos fundidos no total, em qualquer ramo: %d%s.")
                   % (contagem[0], "" if com_chave else t(" (só repositórios públicos)"))]
    for gravidade, nome_secao in ((1, "Quebrado"), (2, "Arrumar"), (3, "Sugestões")):
        itens = ["- **%s**: %s" % (nome, texto)
                 for nome, achados in resultados for g, texto in achados if g == gravidade]
        linhas += ["", "## " + t(nome_secao)] + (itens or [t("Nada.")])
    if provas:
        linhas += ["", t("## Prova semanal")] + ["- **%s**: %s" % p for p in provas]
    if ferramentas:
        linhas += [""] + quadro_ferramentas(ferramentas)
    return "\n".join(linhas) + "\n"


def publicar(repositorio, texto, token, agora):
    antigos = chamar("/repos/%s/issues?state=open&per_page=100" % repositorio, token)
    titulo = "%s: %s" % (t(TITULO), agora.astimezone(FUSO).strftime(t("%d/%m/%Y")))
    novo = chamar("/repos/%s/issues" % repositorio, token, {"title": titulo, "body": texto})
    for item in antigos:
        if "pull_request" not in item and item["title"].startswith(t(TITULO) + ":"):
            chamar("/repos/%s/issues/%d" % (repositorio, item["number"]), token,
                   {"state": "closed"}, "PATCH")
    return novo["html_url"]


def carregar_config(caminho="config.json"):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            return json.load(arquivo)
    except FileNotFoundError:
        return {}


def main():
    repositorio = os.environ["GITHUB_REPOSITORY"]
    dono = repositorio.split("/")[0]
    token_casa = os.environ["GITHUB_TOKEN"]
    chave = os.environ.get("SAVE_TOKEN", "")
    token = chave or token_casa
    config = carregar_config()
    ajustar(config)
    agora = datetime.now(timezone.utc)

    # O relatorio cita repositorios privados: nunca publicar em repositorio publico.
    casa = chamar("/repos/" + repositorio, token_casa)
    if chave and not casa["private"]:
        sys.exit(t("Este repositório é público. Deixe-o privado antes de usar a chave."))

    repos = listar_repos(dono, token, bool(chave))
    resultados = []
    for repo in sorted(repos, key=lambda r: r["name"].lower()):
        nome = repo["name"]
        try:
            runs = chamar("/repos/%s/%s/actions/runs?per_page=30&branch=%s"
                          % (dono, nome, urllib.parse.quote(repo["default_branch"])), token)
            achados = problemas_do_repo(repo, ultimas_falhas(runs["workflow_runs"]), agora)
        except Falha as erro:
            achados = problemas_do_repo(repo, [], agora)
            achados.append((2, t("não conferi as automações (%s)") % erro.codigo))
        resultados.append((nome, achados))

    provas = [(nome, prova(dono, nome, token)) for nome in config.get("provas", [])]
    try:
        contagem = pontos(dono, chave, agora)
    except Falha:
        contagem = None

    texto = montar(dono, repos, resultados, provas, contagem, bool(chave), agora,
                   respostas_aceitas(dono, token_casa), config.get("ja_tenho", []),
                   [ferramenta(dono, r, token) for r in sorted(repos, key=lambda r: r["name"].lower())])
    print(t("Aviso publicado:"), publicar(repositorio, texto, token_casa, agora))


if __name__ == "__main__":
    main()
