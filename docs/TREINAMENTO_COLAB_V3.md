# Guia de Publicação no GitHub e Execução no Google Colab — FormaisAutoQwen V3

Este guia descreve o fluxo completo para publicar a pasta `FormaisAutoQwen_Implementacao/` em um repositório GitHub limpo (sem backups da V1/V2 ou credenciais) e executar o treinamento LoRA de `Qwen/Qwen3-0.6B` no Google Colab (GPU T4) salvando os resultados no Google Drive.

---

## Parte 1 — Publicação no GitHub (a partir de `FormaisAutoQwen_Implementacao/`)

> ⚠️ Execute os comandos abaixo **dentro da pasta `FormaisAutoQwen_Implementacao/`** (nunca na pasta pai onde ficam os backups `.zip` da V1/V2).

1. **Inicialize o repositório Git e verifique os arquivos que serão incluídos:**
   ```powershell
   cd "c:\Users\Pedro\OneDrive\Área de Trabalho\FormaisAutoQwen\FormaisAutoQwen_Implementacao"
   git init
   git branch -M main
   git status
   ```
   Confirme que **não** aparecem backups (`FormaisAutoQwen_backup_*`), arquivos `.zip`, `.safetensors`, `.bin`, `.pt`, `.env` ou credenciais.

2. **Crie o primeiro commit:**
   ```powershell
   git add .
   git status
   git commit -m "Preparar FormaisAutoQwen V3 (motor AFD, dataset v3_corrigida e notebook Colab)"
   ```

3. **Crie um repositório vazio no GitHub** (ex.: `FormaisAutoQwen`) e conecte o remoto:
   ```powershell
   git remote add origin https://github.com/SEU_USUARIO/FormaisAutoQwen.git
   git push -u origin main
   ```

---

## Parte 2 — Execução do Treinamento no Google Colab (GPU T4)

1. **Abra o notebook no Google Colab:**
   - Acesse [https://colab.research.google.com/](https://colab.research.google.com/), vá em **Arquivo → Abrir notebook → GitHub**, informe `https://github.com/SEU_USUARIO/FormaisAutoQwen` e selecione `FormaisAutoQwen_V3_Treinamento.ipynb` (ou faça upload do `.ipynb`).

2. **Ative a GPU T4:**
   - Menu **Ambiente de execução → Alterar o tipo de ambiente de execução → Acelerador de hardware: GPU T4**.

3. **Configure a URL do seu repositório na Seção 2 do notebook:**
   ```python
   GITHUB_REPO_URL = "https://github.com/SEU_USUARIO/FormaisAutoQwen.git"
   GITHUB_BRANCH = "main"
   ```

4. **Execute as células em ordem:**
   - **Seção 1:** Verifica disponibilidade da GPU T4.
   - **Seção 2:** Clona o repositório GitHub em `/content/FormaisAutoQwen` (ou atualiza com `git pull` se já existir).
   - **Seção 3:** Instala dependências a partir de `requirements_colab.txt` do repositório clonado.
   - **Seção 4:** Importa bibliotecas, define semente (`42`) e registra todas as versões em `LIB_VERSIONS`.
   - **Seção 5:** Monta o Google Drive em `/content/drive/MyDrive/FormaisAutoQwen_V3/resultados/` e aponta a leitura de dados exclusivamente para:
     - `/content/FormaisAutoQwen/data/v3_corrigida/train.jsonl` (191 exemplos)
     - `/content/FormaisAutoQwen/data/v3_corrigida/val.jsonl` (26 exemplos)
     - *(O arquivo `test.jsonl` permanece isolado e não é carregado).*
   - **Seções 6–7:** Carrega o tokenizer oficial de `Qwen/Qwen3-0.6B`, mede os tokens reais com `apply_chat_template` e mantém `max_length = 1024`.
   - **Seções 8–10:** Aplica LoRA (`r=16`, `lora_alpha=32`), configura `SFTTrainer` com `eval_strategy="epoch"` e executa o treino com retomada automática de checkpoint (`RESUME_FROM_CHECKPOINT = "auto"`).
   - **Seções 11–13:** Salva no Google Drive:
     - `MyDrive/FormaisAutoQwen_V3/resultados/checkpoints/`
     - `MyDrive/FormaisAutoQwen_V3/resultados/adaptador_final/`
     - `MyDrive/FormaisAutoQwen_V3/resultados/metrics_history.json`
     - `MyDrive/FormaisAutoQwen_V3/resultados/loss_curve_v3.png`
     - `MyDrive/FormaisAutoQwen_V3/resultados/run_metadata.json`
     - Tabela comparativa descritiva com o histórico da V2.

---

## Parte 3 — Retomada em caso de queda de sessão no Colab

Se o Colab desconectar durante o treino:
1. Reconecte a GPU T4 e execute novamente as Seções 1 a 8.
2. Na Seção 10, deixe `RESUME_FROM_CHECKPOINT = "auto"`: o notebook localizará o último `checkpoint-*` salvo no Google Drive e retomará automaticamente.

---

## Parte 4 — Após o treinamento

Baixe `adaptador_final/` do Google Drive para `FormaisAutoQwen_Implementacao/adapters/v3/` (ignorado pelo `.gitignore`) e avalie o modelo sobre `data/v3_corrigida/test.jsonl`.
