# Ideias — MediaForge

Lista de ideias e melhorias futuras para a MediaForge.

---

## Downloads em série (fila de ficheiros/URLs)

- Adicionar uma **listbox** na interface para colocar vários endereços de vídeo.
- Possibilidade de **adicionar vários URLs de uma vez** (um por linha, colar do clipboard, ou importar de um `.txt`).
- **Fila de download em série** (um de cada vez, na ordem da lista), com:
  - reordenação (mover para cima/baixo),
  - remover itens individuais,
  - estado por item (pendente / a transferir / concluído / erro).
- Opção para **reutilizar as mesmas definições** (formato, qualidade, pasta) para toda a fila, ou definir por item.
- Retomar/pausar a fila; pular para o próximo em caso de erro.

## Detecção de playlists do YouTube

- Detectar automaticamente URLs de **playlist** (`list=...`) do YouTube.
- Perguntar ao utilizador: transferir **um vídeo** ou a **playlist inteira**.
- Mostrar o número de vídeos da playlist e permitir escolher um **intervalo** (ex.: do vídeo 1 ao 10).
- Opção para parar a playlist a meio e retomar depois.
- (Actualmente a app usa `noplaylist: True` — seria preciso tornar isto configurável.)

## Suporte a várias plataformas sociais

- Garantir/testar extractores para as principais plataformas além do YouTube:
  - Instagram (Reels, Posts, Stories)
  - Facebook (vídeos, Reels)
  - TikTok
  - X / Twitter
  - Reddit (vídeos com áudio)
  - Vimeo
  - Twitch (clips e VODs)
  - Pinterest
- Detecção automática da plataforma a partir do URL (o yt-dlp já faz isto, mas falta testar/validar cada uma).
- Mensagens de erro específicas por plataforma (ex.: conteúdo privado, restrição de idade, login necessário).
- Suporte a **cookies** (`cookiesfrombrowser`) para plataformas que exigem sessão iniciada (Instagram, Facebook, Twitter).

---

## Outras notas

- O yt-dlp já suporta centenas de sites via extractores genéricos; o foco aqui é validar e afinar a experiência nas plataformas sociais mais usadas.
- Qualquer funcionalidade nova deve manter: gravação com áudio (merge via ffmpeg), registo no `Data/Logs/session_*.log`, e a interface em português.
