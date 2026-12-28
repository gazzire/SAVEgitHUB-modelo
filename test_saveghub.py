import unittest
from datetime import datetime, timezone
from unittest import mock

import saveghub

AGORA = datetime(2026, 12, 28, 12, 0, tzinfo=timezone.utc)


def repo(**mudancas):
    base = {"name": "x", "archived": False, "fork": False, "size": 50, "private": False,
            "license": {"key": "mit"}, "description": "d", "open_issues_count": 0,
            "pushed_at": "2026-12-27T00:00:00Z"}
    base.update(mudancas)
    return base


class Regras(unittest.TestCase):
    def test_repo_em_ordem(self):
        self.assertEqual(saveghub.problemas_do_repo(repo(), [], AGORA), [])

    def test_sem_licenca_so_vale_para_publico(self):
        self.assertTrue(saveghub.problemas_do_repo(repo(license=None), [], AGORA))
        self.assertEqual(saveghub.problemas_do_repo(repo(license=None, private=True), [], AGORA), [])

    def test_parado(self):
        achados = saveghub.problemas_do_repo(repo(pushed_at="2026-01-01T00:00:00Z"), [], AGORA)
        self.assertIn("parado", achados[0][1])

    def test_so_a_ultima_rodada_conta(self):
        runs = [{"name": "a", "conclusion": "success", "html_url": "u"},
                {"name": "a", "conclusion": "failure", "html_url": "u"},
                {"name": "b", "conclusion": "cancelled", "html_url": "u"},
                {"name": "b", "conclusion": "failure", "html_url": "v"}]
        self.assertEqual(saveghub.ultimas_falhas(runs), [("b", "v")])

    def test_mesma_automacao_com_dois_nomes(self):
        runs = [{"workflow_id": 1, "name": "Build", "conclusion": "failure", "html_url": "u"},
                {"workflow_id": 1, "name": ".github/workflows/build.yml", "conclusion": "failure",
                 "html_url": "v"}]
        self.assertEqual(saveghub.ultimas_falhas(runs), [("Build", "u")])

    def test_relatorio_avisa_sem_chave(self):
        texto = saveghub.montar("alguem", [repo()], [("x", [])], [], None, False, AGORA)
        self.assertIn("privados não foram conferidos", texto)
        self.assertIn("não conferi", texto)

    def test_busca_zerada_vira_nao_conferi(self):
        with mock.patch.object(saveghub, "chamar", return_value={"total_count": 0}):
            self.assertIsNone(saveghub.pontos("alguem", "", AGORA))

    def test_quadro_de_medalhas(self):
        texto = "\n".join(saveghub.quadro_medalhas([194, 185, 7], 0, 16, ["YOLO"]))
        self.assertIn("| Pull Shark | +7 | 185 | faltam 839 para ouro (1024) |", texto)
        self.assertIn("| Galaxy Brain | - | 0 | faltam 2 para simples (2) |", texto)
        self.assertIn("| Starstruck | - | 16 | faltam 112 para bronze (128) |", texto)
        self.assertIn("| Pair Extraordinaire | - | - | não conferi |", texto)
        self.assertIn("YOLO", texto)

    def test_inventario_sem_versao(self):
        def falso(caminho, token):
            if "releases" in caminho:
                raise saveghub.Falha(404, caminho)
            return {"workflows": [{"name": "Testes", "state": "active"}]}
        with mock.patch.object(saveghub, "chamar", falso):
            f = saveghub.ferramenta("alguem", repo(description="a|b", has_pages=True), "")
        self.assertEqual((f["automacoes"], f["versao"], f["usa"]), ("Testes", "-", "site"))
        self.assertIn("| x | a/b |", saveghub.quadro_ferramentas([f])[-1])

    def test_relatorio_em_ingles(self):
        self.addCleanup(saveghub.ajustar, {})
        saveghub.ajustar({"idioma": "en", "fuso": 1})
        achados = saveghub.problemas_do_repo(repo(description=None), [], AGORA)
        texto = saveghub.montar("someone", [repo()], [("x", achados)], [], [20, 20, 1], False, AGORA, 0)
        for trecho in ("report for 2026-12-28 13:00 (UTC+1)", "## Achievements", "no description",
                       "108 to go for silver (128)", "private repositories were not checked"):
            self.assertIn(trecho, texto)
        for trecho in ("faltam", "Nada.", "relatório"):
            self.assertNotIn(trecho, texto)


if __name__ == "__main__":
    unittest.main()
