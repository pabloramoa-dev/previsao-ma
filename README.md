# Previsão Maranhão — @previsaoma

Pipeline do Maranhão, no mesmo motor da rede: MET Norway + INMET, Bira de manhã, Bia à noite, quadro regional HyperFrames, voz Kokoro.

**Cobertura:** os 217 municípios. As 21 microrregiões do IBGE (`config/regioes.json`) estão agrupadas em 13 regiões de nome conhecido no estado. As cidades alternam por rodízio persistente; em 60 dias simulados, todas aparecem.

| Turno | Horário (America/Fortaleza) | Regiões no quadro |
|---|---|---|
| Manhã — Bira, previsão do dia | 6h | Grande São Luís, Lençóis e Munim, Baixada, Litoral Ocidental, Gurupi, Pindaré, Baixo Parnaíba |
| Resumo de alertas | 14h | Avisos oficiais INMET/Defesa Civil (IDAP) para municípios do MA (IBGE 21); publica só com aviso laranja/vermelho elegível |
| Noite — Bia, amanhã comparado com hoje | 18h | Grande São Luís, Mearim, Itapecuru e Cocais, Centro, Região Tocantina, Sertão, Sul |

Os dois grupos de regiões trocam de turno a cada dia (`quadro_alternado`): a tabela vale para um dia e se inverte no seguinte. Cada dia cobre as 13 regiões, e quem vê só um dos turnos conhece todas em dois dias.

**Peculiaridades regionais:** `config/peculiaridades.yaml` traz frases próprias do Maranhão (maré e ferry em São Luís, lagoas dos Lençóis, campos da Baixada, rios Mearim, Pindaré, Itapecuru e Tocantins, chuva que começa antes no sul, estiagem). Entra no máximo uma por vídeo, e só se a época e a previsão do dia a sustentarem. O canal não coleta maré nem nível de rio: as frases orientam a consultar, nunca anunciam.

**Nome atualizado:** Governador Edison Lobão aparece como Ribeirãozinho do Maranhão, como já está no IBGE; o nome antigo continua reconhecido.

**Limite conhecido:** a malha em `assets/ma` traz só as ilhas de alguns municípios do litoral ocidental. As coordenadas usadas na previsão são as das sedes.

Legendas com palavras-chave naturais, cidades e fontes, sem hashtags. Limite de 120 segundos. Históricos e filas começam vazios. Nenhuma credencial de outro canal foi copiada.

## Situação e conexão

Código preparado; publicação permanece inativa até conexão e validação.  Os horários do GitHub Actions estão preparados, mas dependem de `AUTOMATION_ENABLED=true`; o agendador pode atrasar. Um disparador externo pontual não foi instalado.

Em Settings → Secrets and variables → Actions:

| Tipo | Nome | Valor |
|---|---|---|
| Secret | IG_USER_ID | ID da conta profissional @previsaoma |
| Secret | IG_ACCESS_TOKEN | Token autorizado para essa conta e publicação |
| Variable | EXPECTED_IG_USERNAME | previsaoma |
| Variable | AUTOMATION_ENABLED | false durante os testes; true após validação |
| Variable | IG_CONNECTED_AT | Data real de conexão verificada, ISO 8601 com fuso |

O repositório é público: a mídia vai para a Meta pelos Releases do próprio repositório (sem Cloudinary). Se um dia ficar privado, será preciso `CLOUDINARY_URL`.

1. Cadastrar as credenciais por interface segura; não colocar tokens em arquivos, commits ou mensagens.
2. Executar **Token Health**, conferir status `verified`, destino e identidade.
3. Executar **Piloto Maranhão — previsão atualizada (sem publicar)** e conferir MP4, voz, legenda e capa.
4. Executar plantão com simulação e confirmar filtro MA. Simulações não podem publicar.
5. Confirmar hospedagem acessível, registrar IG_CONNECTED_AT e ativar AUTOMATION_ENABLED.

A base mantém uma pausa interna de 96 horas após a conexão, não uma exigência da Meta. A variável IG_LIBERACAO_ANTECIPADA=autorizada permite antecipação somente quando o titular a solicitar. O atendimento aos comentários é uma integração separada e não foi conectado.

## Validação local

```bash
pip install -r requirements/test.txt shapely pillow
python scripts/isolation_guard.py
python -m scripts.validar_estado
python -m scripts.ma.validar_territorio
python -m scripts.sincronizar_marca --check
python -m pytest -q
```
