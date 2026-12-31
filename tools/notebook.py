"""Static bilingual notebook controls. File contents stay in the browser."""

from html import escape


def notebook(en: bool) -> str:
    def t(pt, english):
        return english if en else pt

    fields = {
        'hypotheses': t('Memórias e hipóteses por testar', 'Memories and hypotheses to test'),
        'confirmed': t('Parentescos documentados · indique a citação de cada um',
                       'Documented relationships · cite each one'),
        'evidence': t('Provas · quem leu o quê, quando e o que demonstra',
                      'Evidence · who read what, when and what it proves'),
        'citations': t('Citações · arquivo, livro, página, assento e ligação, se conhecidos',
                       'Citations · archive, book, page, entry and link where known'),
        'searches': t('Pesquisas · data, local, anos, resultado ou erro',
                      'Searches · date, place, years, result or error'),
        'contradictions': t('Contradições e pessoas com o mesmo nome',
                            'Conflicts and people with the same name'),
        'next': t('Próximo passo', 'Next step'),
    }
    inputs = [
        f'<div><label for="note-{key}">{escape(label)}</label>'
        f'<textarea id="note-{key}" autocomplete="off" spellcheck="false" data-note="{key}" rows="2"></textarea></div>'
        for key, label in fields.items()
    ]
    return f"""
<div id="notebook">
  <p>{t('Abra um ficheiro ou escreva uma pista sobre alguém já falecido. Basta uma nota.', 'Open a file or add a clue about a deceased relative. One note is enough.')}</p>
  <p>{t('O Raízes não guarda as notas. Guarde o ficheiro em privado antes de sair. Não tem palavra-passe.', 'Raízes does not store notes. Save the file privately before leaving. It has no password.')}</p>
  <noscript>{t('Ative o JavaScript para usar a Caderneta.', 'Enable JavaScript to use the notebook.')}</noscript>
  <div hidden id="note-controls">
    <label for="note-file">{t('Abrir Caderneta guardada', 'Open saved notebook')}</label>
    <input type="file" id="note-file" accept=".json,application/json">
    <div id="note-open-status" role="status"></div>
    {inputs[0]}
    <details id="note-more"><summary>{t('Mais notas (opcional)', 'More notes (optional)')}</summary>
      {''.join(inputs[1:])}
    </details>
    <button type="button" class="btn" id="note-save">{t('Guardar ficheiro', 'Save file')}</button>
    <p id="note-download" role="status"></p>
    <button type="button" class="btn btn--ghost" id="note-saved" hidden>{t('Confirmei que o ficheiro foi guardado', 'I verified the file was saved')}</button>
    <p>{t('Para continuar noutra conversa, reveja o texto abaixo. Se o colar, o serviço escolhido recebe tudo o que lá estiver.', 'To continue in another chat, review the text below. Pasting it shares everything in it with that service.')}</p>
    <label for="note-preview">{t('Mensagem para o assistente', 'Message for your assistant')}</label>
    <textarea id="note-preview" spellcheck="false" rows="6" readonly></textarea>
    <label><input id="note-private" type="checkbox"> {t('Verifiquei que não há dados de pessoas vivas, menores ou informação sensível.', 'I checked for and excluded living people, minors and sensitive information.')}</label>
    <button type="button" class="btn btn--ghost" id="note-copy" disabled>{t('Copiar para continuar', 'Copy to resume')}</button>
    <p role="status" id="note-status"></p>
  </div>
</div>"""
