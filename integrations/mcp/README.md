# Servidor MCP

Um servidor MCP de leitura, em Python, sem dependências. Expõe as fontes verificadas, os módulos do
método e os casos como ferramentas e recursos.

## Porque existe

Para um agente poder responder «que fontes tens para a Madeira?» sem que o utilizador cole um ficheiro
de 40 KB na conversa. Nada mais. **Não** dá acesso aos arquivos portugueses, e não finge que dá.

## Arrancar

```bash
python integrations/mcp/genealogia_pt_mcp.py
```

Fica à escuta em stdio, com mensagens JSON-RPC 2.0 delimitadas por linha.

## Registar num cliente

Claude Desktop (`claude_desktop_config.json`), Vibe (`.vibe/config.json`) ou qualquer cliente
compatível:

```json
{
  "mcpServers": {
    "genealogia-pt": {
      "command": "python",
      "args": ["/caminho/absoluto/para/genealogia-pt/integrations/mcp/genealogia_pt_mcp.py"]
    }
  }
}
```

No Windows, use `python` ou o caminho completo do interpretador. Se o cliente não encontrar o
repositório, verifique que o caminho é absoluto — o servidor resolve a raiz a partir da própria
localização.

## Ferramentas

| Ferramenta | Argumentos | Devolve |
| --- | --- | --- |
| `list_sources` | `region?`, `level?` | Lista com identificador, região, nível e data. |
| `get_source` | `id` | Ficha completa: cobertura, pesquisa, acesso, alternativa, evidência. |
| `search_sources` | `term` | Fontes cujo texto contém o termo. |
| `list_modules` | — | Os catorze módulos. |
| `plan_research` | Ficha de [pesquisa](../../exemplos/pesquisa.json) | Variantes, candidatos, rede e minuta. Só falecidos. |
| `get_module` | `slug` | Texto completo do módulo. |
| `list_cases` | — | Os seis casos. |
| `get_case` | `slug` | Texto completo do caso. |

## Recursos

| URI | Conteúdo |
| --- | --- |
| `genealogia://sources` | Diretório completo, em JSON. |
| `genealogia://guide` | Guia de ficheiro único, em Markdown (requer `tools/build.py`). |
| `genealogia://metodo/<slug>` | Um módulo. |
| `genealogia://casos/<slug>` | Um caso. |

## Testar à mão

```bash
printf '%s\n' \
  '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{}}' \
  '{"jsonrpc":"2.0","id":2,"method":"tools/list"}' \
  '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"list_sources","arguments":{"region":"Madeira"}}}' \
  | python integrations/mcp/genealogia_pt_mcp.py
```

## Limites

- **Só leitura.** Não escreve GEDCOM nem altera ficheiros. Para gerar GEDCOM use
  `tools/gedcom.py`.
- **Sem rede.** Se quiser que um agente leia uma página que exige JavaScript, o caminho continua a
  ser o utilizador abrir a página e colar o texto.
- **Versão do protocolo.** `2025-06-18`. O servidor responde a `initialize` com as capacidades
  `tools` e `resources` e ignora notificações, como manda a especificação.
