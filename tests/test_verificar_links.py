"""O verificador de endereços distingue avaria de bloqueio — e a rede fica de fora."""

from __future__ import annotations

import contextlib
import io
import unittest

from comum import RAIZ

import tools.verificar_links as vl

def classificar(status, cabecalhos=None, corpo=''):
    return vl.classificar(status, cabecalhos, corpo)[0]


class Classificacao(unittest.TestCase):
    def test_um_200_limpo_abre(self):
        self.assertEqual(('abre', 'HTTP 200'), vl.classificar(200, {}, '<h1>Arquivo</h1>'))

    def test_recusa_de_robot_nao_e_avaria(self):
        for status in (401, 403, 429):
            with self.subTest(status=status):
                self.assertEqual('bloqueado a robôs', classificar(status))
        self.assertEqual('bloqueado a robôs', classificar(200, {}, 'Just a moment...'))
        self.assertEqual('bloqueado a robôs',
                         classificar(503, {'cf-mitigated': 'challenge'}, ''))
        self.assertEqual('bloqueado a robôs',
                         classificar(200, {}, 'introduza o código do captcha'))
        self.assertEqual('bloqueado a robôs',
                         classificar(200, {}, 'Verificação de segurança em curso'))

    def test_um_404_e_avaria(self):
        for status in (404, 410, 400, 451):
            with self.subTest(status=status):
                self.assertEqual('erro real', classificar(status))
                self.assertIn(str(status), vl.classificar(status, {}, '')[1])

    def test_o_marcador_diz_o_que_decidiu(self):
        _, marcador = vl.classificar(200, {}, 'Please enable JavaScript and cookies')
        self.assertIn('enable javascript and cookies', marcador)
        _, marcador = vl.classificar(403, {}, '')
        self.assertEqual('HTTP 403', marcador)

    def test_um_200_vazio_nao_e_leitura(self):
        self.assertEqual('desconhecido', classificar(200, {}, '<p>A atualizar dados</p>'))
        self.assertEqual('desconhecido', classificar(503, {}, ''))

    def test_sem_resposta_o_motivo_decide(self):
        self.assertEqual(('erro real', 'DNS: o nome não resolve'), vl.classificar(None, {}, 'dns'))
        self.assertEqual(('desconhecido', 'tempo esgotado'), vl.classificar(None, {}, 'tempo'))
        self.assertEqual('desconhecido', classificar(None, {}, 'tls'))
        self.assertEqual('desconhecido', classificar(None, {}, 'motivo inventado'))


class Proposta(unittest.TestCase):
    def test_um_bloqueio_propoe_bloqueado(self):
        self.assertEqual('bloqueado', vl.propor('bloqueado a robôs', 'imagem'))
        self.assertEqual('bloqueado', vl.propor('erro real', 'registo'))

    def test_um_endereco_que_abre_nao_sobe_o_nivel(self):
        for nivel in ('catálogo', 'registo', 'imagem', 'bloqueado'):
            with self.subTest(nivel=nivel):
                self.assertIsNone(vl.propor('abre', nivel))

    def test_sem_nada_a_mudar_nao_ha_proposta(self):
        self.assertIsNone(vl.propor('bloqueado a robôs', 'bloqueado'))
        self.assertIsNone(vl.propor('desconhecido', 'imagem'))


class SemRede(unittest.TestCase):
    def test_o_plano_nao_faz_pedidos_nem_mexe_nos_dados(self):
        antes = [dict(fonte) for fonte in vl.recolher()]
        self.assertEqual(63, len(antes))
        self.assertTrue(all(fonte['url'].startswith('http') for fonte in antes))

        falsa = lambda url: (403, {}, '')  # noqa: E731
        linhas = vl.verificar(antes, pedir=falsa, pausa=0)
        self.assertEqual(set(antes[0]), set(vl.recolher()[0]), 'o verificador mexeu na fonte')
        self.assertEqual(len(antes), len(linhas))
        self.assertEqual(['bloqueado a robôs'], sorted({linha['classificacao'] for linha in linhas}))

    def test_sem_o_flag_nao_ha_pedido(self):
        saida = io.StringIO()
        with contextlib.redirect_stdout(saida):
            self.assertEqual(0, vl.main([]))
        self.assertIn('Nenhum pedido foi feito', saida.getvalue())


class Relatorio(unittest.TestCase):
    def test_a_tabela_diz_o_que_se_viu_e_o_que_se_propoe(self):
        fontes = vl.recolher()
        respostas = {fontes[0]['url']: (404, {}, ''), fontes[1]['url']: (200, {}, '<h1>ok</h1>')}
        linhas = vl.verificar(fontes[:2], pedir=lambda url: respostas[url], pausa=0)
        texto = vl.relatorio(linhas, '2026-12-29')
        self.assertIn('| fonte | nível | classificação | status | marcador | nível proposto |', texto)
        self.assertIn('2026-12-29', texto)
        self.assertIn('Nenhum `checked` e nenhum `level` foram alterados', texto)
        self.assertIn(f"`{fontes[0]['id']}`", texto)
        self.assertIn('erro real', texto)

    def test_fica_vermelho_so_quando_um_nivel_desce(self):
        linhas = [
            {'id': 'a', 'nivel': 'imagem', 'proposto': 'bloqueado'},
            {'id': 'b', 'nivel': 'catálogo', 'proposto': 'bloqueado'},
            {'id': 'c', 'nivel': 'bloqueado', 'proposto': None},
        ]
        self.assertEqual(['a'], [linha['id'] for linha in vl.baixaram(linhas)])

    def test_o_relatorio_nao_esta_no_repositorio(self):
        excluidos = (RAIZ / '.gitignore').read_text(encoding='utf-8')
        self.assertIn('relatorios/', excluidos)


if __name__ == '__main__':
    unittest.main()
