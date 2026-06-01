# CTF Announcer 🎙️

Um anunciador inteligente para eventos de Capture The Flag (CTF) que integra Discord, síntese de voz e controle de áudio.

## 📋 Descrição

CTF Announcer é uma aplicação Python que automatiza anúncios em eventos de CTF. Ele monitora um canal Discord, gera áudio sintetizado usando ElevenLabs, reproduz notificações com fundo musical e gerencia o volume do Spotify automaticamente através de fade in/fade out.

## 🎯 Funcionalidades

- 🤖 **Integração Discord**: Conecta-se a um canal específico para capturar eventos
- 🗣️ **Síntese de Voz**: Converte texto em fala natural usando ElevenLabs
- 🎵 **Reprodução de Áudio**: Toca notificações com controle de volume via Pygame
- 🎚️ **Gerenciamento de Spotify**: Fade automático do volume do Spotify durante anúncios
- 💻 **Interface Web**: Dashboard Flask para interação com o sistema

## 📁 Estrutura do Projeto

```
ctf-anouncer/
├── main.py              # Aplicação principal
├── choose_phrase.py     # Seleção de frases de anúncio
├── list.py              # Listador de vozes disponíveis
└── README.md            # Este arquivo
```

### Arquivos

- **main.py**: Arquivo principal que integra Discord, ElevenLabs, Pygame e Flask
- **choose_phrase.py**: Módulo interativo para seleção e personalização de frases de anúncio
- **list.py**: Utilitário para listar todas as vozes disponíveis no ElevenLabs

## 🛠️ Requisitos

- Python 3.8+
- discord.py
- elevenlabs
- pygame
- flask
- python-dotenv
- PulseAudio (para controle do Spotify em Linux)

## ⚙️ Configuração

### 1. Instalar dependências

```bash
pip install discord.py elevenlabs pygame flask python-dotenv
```

### 2. Configurar Variáveis de Ambiente

Crie um arquivo `.env` na raiz do projeto. Exemplo:

```env
# Discord
CHANNEL_ID=1234567890123456789
DISCORD_TOKEN=your_discord_bot_token_here

# ElevenLabs
ELEVENLABS_API_KEY=sk_your_elevenlabs_api_key_here
```

**Como obter as variáveis:**

#### 🤖 Discord
1. Aceda ao [Discord Developer Portal](https://discord.com/developers/applications)
2. Clique em "New Application" e nomeie a sua aplicação
3. Vá para "Bot" e clique "Add Bot"
4. Copie o token (esta é a sua `DISCORD_TOKEN`)
5. Em "OAuth2" > "URL Generator", selecione `bot` e `Send Messages`, `Read Messages`
6. Use a URL gerada para adicionar o bot ao seu servidor
7. Obtenha o ID do canal no Discord clicando com botão direito no canal (ativar modo de desenvolvedor)

#### 🗣️ ElevenLabs
1. Crie uma conta em [ElevenLabs](https://elevenlabs.io)
2. Vá para "Account" > "API Key"
3. Copie a sua chave API (`ELEVENLABS_API_KEY`)

**Estrutura do `.env`:**
```
# Obrigatório - Configurações Discord
CHANNEL_ID=seu_id_do_canal_discord
DISCORD_TOKEN=seu_token_do_bot_discord

# Obrigatório - Configurações ElevenLabs
ELEVENLABS_API_KEY=sua_chave_de_api_elevenlabs
```

⚠️ **Importante**: Nunca faça commit do arquivo `.env` para o repositório! Adicione-o ao `.gitignore`:
```
.env
```

### 3. Preparar Áudio

Coloque o arquivo de som de fundo `alex_kizenkov-dark-pulse-rising-logo-499338.mp3` no diretório raiz.

## 🚀 Como Usar

### Escolher Frases Personalizadas

```bash
python choose_phrase.py
```

Interface interativa que permite:
- **Criar frases personalizadas**: Defina anúncios únicos para o seu evento
- **Selecionar frases**: Escolha entre frases pré-definidas ou criadas
- **Configurar voz**: Escolha qual voz será usada para cada frase
- **Gerenciar lista**: Editar, deletar ou reutilizar frases salvas

Exemplo de uso:
```
Escolha uma frase ou crie uma nova:
1. "Primeira bandeira capturada!"
2. "A equipe azul marcou ponto!"
3. Criar nova frase
```

### Listar Vozes Disponíveis

```bash
python list.py
```

Mostra todas as vozes disponíveis no ElevenLabs com seus IDs.

### Executar a Aplicação

```bash
python main.py
```

A aplicação iniciará:
- Conexão com Discord
- Servidor Flask (acesse em `http://localhost:5000`)
- Sistema de fila de anúncios
- Reprodução de frases configuradas com as vozes escolhidas

## 🎤 Recursos Técnicos

### Controle de Spotify

O sistema detecta automaticamente o Spotify rodando e aplica fade suave do volume:
- **Fade Out**: Reduz o volume quando um anúncio começa
- **Fade In**: Aumenta o volume após o anúncio terminar

### Processamento de Áudio

- Síntese de voz via ElevenLabs API
- Reprodução com Pygame
- Suporte para múltiplas vozes
- Fila de anúncios para processamento sequencial

### Interface Web

Dashboard Flask que permite:
- Visualizar estado do sistema
- Enviar anúncios manuais
- Gerenciar configurações

## 🔧 Desenvolvimento

### Estrutura de Código

- Utiliza threading para operações assíncronas
- Fila thread-safe para gerenciar anúncios
- Integração com subprocess para controle de PulseAudio

## 📝 Notas

- O projeto está otimizado para ambientes Linux com PulseAudio
- Requer permissões para acessar controles de áudio do sistema
- A síntese de voz requer conexão com a API ElevenLabs

## 📄 Licença

Projeto personalizado para eventos CTF.

## 🙋 Suporte

Para mais informações sobre as ferramentas utilizadas:
- [discord.py](https://discordpy.readthedocs.io/)
- [ElevenLabs API](https://elevenlabs.io/docs)
- [Pygame](https://www.pygame.org/)
- [Flask](https://flask.palletsprojects.com/)
