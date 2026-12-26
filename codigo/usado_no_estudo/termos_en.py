"""Glossário único: termos técnicos que ficam em inglês no texto exibido (decisão do João, 26/12/2026).
Os CSVs aprovados não mudam; a troca vale para figuras (en) e tabelas em LaTeX (enl, com itálico).
Fora do glossário, por serem termos correntes em português ou construtos do autor: dívida de coordenação, prospecção, cenário, triagem, matriz de delegação."""
import re
# (português, termo em inglês entre asteriscos). A ordem importa: expressões longas primeiro.
G = [
 ("Níveis: 0, humano; 1, humano no laço; 2, humano sobre o laço; 3, humano fora do laço.", "Níveis: 0, a pessoa executa; 1, *human-in-the-loop* (a IA sugere e a pessoa decide cada item); 2, *human-on-the-loop* (a IA executa e a pessoa verifica por amostragem ou exceção); 3, *human-out-of-the-loop* (a IA executa sem verificação)."),
 ("Humano no laço", "*Human-in-the-loop*"),
 ("Prospecção de competências sob mudança", "*Skills foresight* sob mudança"),
 ("Oportunidade, convergência e previsão tecnológica", "*Technology opportunity discovery*, *technology convergence* e *technology forecasting*"),
 ("previsão computacional", "*forecasting* computacional"),
 ("Fluxos híbridos de ciclo completo", "*Workflows* híbridos de ciclo completo"),
 ("Fluxos de ponta a ponta", "*Workflows* *end-to-end*"), ("fluxos sem especialistas", "*workflows* sem especialistas"),
 ("além da varredura", "além do *horizon scanning*"), ("Varredura", "*Horizon scanning*"), ("varredura", "*horizon scanning*"),
 ("sinais fracos", "*weak signals*"), ("sinal fraco", "*weak signal*"),
 ("verdade-terreno", "*ground truth*"), ("engenharia de prompts", "*prompt engineering*"),
 ("Confiança excessiva", "*Overreliance*"), ("confiança excessiva", "*overreliance*"),
 ("amostra reservada", "amostra *holdout*"),
 ("o backtesting retrospectivo", "o *backtesting*"), ("workshop", "*workshop*"), ("recall", "*recall*")]
def en(t, a="", b=""):
    for p, e in G: t = re.sub(rf"(?<![\w*{{]){re.escape(p)}(?!\w)", lambda _: e, t)
    return re.sub(r"\*([A-Za-z][A-Za-z \-]*?)\*", rf"{a}\1{b}", t)
enl = lambda t: en(t, r"\\emph{", "}")
