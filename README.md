# BeyondTrust Password Safe Configuration Auditor (v1.0.0)

Ferramenta automatizada em Python 3.14+ projetada para realizar auditorias periódicas e pontuais das configurações de segurança de ativos, sistemas e credenciais integradas ao **BeyondTrust Password Safe (PWS) REST API v3**.

O auditor calcula um **Security Posture Score** com base em políticas recomendadas de rotação e governança de credenciais, alertando sobre lacunas de conformidade.

---

## 🚀 Funcionalidades e Capacidades

### 1. Auditoria de Contas Gerenciadas (Standard)
* **Verificação de Senha Antiga (Stale Passwords)**: Sinaliza qualquer conta cuja senha não foi alterada nos últimos 30 dias (baseado no campo `LastChangeDate`).
* **Verificação de Configuração de Segurança (Account Policies)**: Valida as diretivas de proteção diretamente no payload detalhado de cada conta:
  * **`ApiEnabled`**: Se o acesso programático à credencial via API está ativo.
  * **`CheckPassword` (`CheckPasswordFlag`)**: Se o cofre testa ativamente a validade da senha no destino.
  * **`CheckPasswordAfterRelease` (`ChangePasswordAfterAnyReleaseFlag`)**: Se o cofre altera a senha imediatamente após a devolução (release) da credencial por um usuário.
* **Detecção de Contas Críticas Sem Gerenciamento**: Alerta explicitamente se contas administrativas padrões comuns (ex: `admin`, `administrator`, `root`, `test`, `teste`, `guest`, `convidado`) estão com o gerenciamento automático desligado (`AutoManagementFlag = False`).

### 2. Auditoria de Sistemas Gerenciados (Managed Systems)
* **Associação de Contas e DNS**: Cruza os sistemas cadastrados com as contas existentes. Se um servidor/sistema estiver cadastrado no cofre mas **não possuir nenhuma conta vinculada**, o auditor emite um aviso indicando **provável falha de DNS ou importação**.
* **Automatic Password Change Options**: Sinaliza servidores que estão com o gerenciamento automático desativado.
* **Mapeamento de Políticas de Senha**: Identifica quais regras de complexidade (`PasswordRules`) estão aplicadas a cada servidor integrando os IDs do BeyondTrust a seus nomes amigáveis (ex: `Windows Password Policy`).

### 3. Divisão de Contas Funcionais
* Identifica e monitora separadamente as contas do tipo **Functional Accounts**, validando a taxa de sucesso nos testes de comunicação e integração.

### 4. Integrações de Saída (Integrações V1)
* **CLI Interativo**: Imprime no console um resumo executivo limpo com destaque para alertas críticos.
* **Exportação para CSV**: Permite salvar os achados detalhados de auditoria em uma planilha estruturada para abertura de chamados técnicos ou auditoria externa.
* **Webhooks (Slack / Teams / Discord)**: Envia notificações ricas em Markdown com o Posture Score e resumo de alertas para canais corporativos de segurança.

---

## 🛠️ Instalação e Setup

O projeto utiliza o **`uv`** como gerenciador rápido de pacotes e ambientes virtuais Python.

### 1. Clonar e Inicializar o Ambiente
```bash
# Entrar no diretório do projeto
cd health-check-pws

# Criar ambiente virtual e instalar dependências
uv venv
uv sync
```

### 2. Configurar Variáveis de Ambiente
Crie um arquivo `.env` na raiz do projeto baseado no `.env.example`:
```ini
BEYONDTRUST_API_URL=https://<seu-pws-url>/BeyondTrust/api/public/v3
BEYONDTRUST_API_KEY=sua-api-key-aqui
BEYONDTRUST_RUNAS_USER=api-user
BEYONDTRUST_TIMEOUT=30
PORT=8000
HOST=127.0.0.1

# Opcional - Slack, Teams ou Discord Webhook
BEYONDTRUST_WEBHOOK_URL=https://discord.com/api/webhooks/...
```

---

## 💻 Como Executar

### Modo CLI (Linha de Comando)
Execute a auditoria padrão conectando-se ao BeyondTrust configurado no `.env`:
```bash
uv run python -m src.main run
```

#### Parâmetros do CLI:
* **`--json-output`**: Retorna a resposta completa da auditoria estruturada em JSON (ideal para scripts de terceiros).
* **`--mock`**: Executa a auditoria utilizando massa de dados local em mock (excelente para testar o fluxo de erros ou relatórios localmente).
* **`--csv-output <caminho>`**: Exporta os detalhes de segurança para um arquivo CSV.
  ```bash
  uv run python -m src.main run --csv-output relatorio_seguranca.csv
  ```

---

### Modo API Web (FastAPI)
Você também pode rodar o auditor como um microsserviço que escuta requisições HTTP:

1. **Iniciar o servidor**:
   ```bash
   uv run python -m src.main serve
   ```
2. **Consultar o endpoint**:
   Faça um request `GET` para: `http://127.0.0.1:8000/audit`. O endpoint executará a auditoria e retornará os resultados em formato JSON em tempo real.

---

## 🧪 Executando os Testes Unitários

Para rodar a suíte de testes e validar a formatação do código:

```bash
# Rodar testes
uv run pytest

# Validar estilo de código e formatação
uv run ruff check
uv run ruff format --check
```
