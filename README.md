# RENOWLESS FPS BOOSTER • 1.1

Aplicativo desktop para Windows 10/11, com interface escura em roxo. O objetivo é reduzir a concorrência por CPU e evitar limitações por políticas de energia, com alterações reversíveis. Não é um overclock nem um gerador de frames.

## Instalação
1. Extraia o ZIP para uma pasta local gravável. Não execute de dentro do ZIP.
2. Instale Python 3.12 x64: https://www.python.org/downloads/ (marque Add Python to PATH). O instalador precisa de internet para baixar dependências.
3. Execute `instalar.bat`. Quando terminar, abra `abrir.vbs` para iniciar sem terminal. Caso não abra, use `abrir_debug.bat` para ver o erro.
4. Para editar no VS Code, abra a pasta inteira e selecione `.venv\Scripts\python.exe` como interpretador. No PowerShell, execute ` .\.venv\Scripts\python.exe main.py` (sem espaço inicial, se preferir).
5. Para gerar um EXE, execute `gerar_exe.bat`. O arquivo será criado em `dist\RenowlessFPSBooster.exe`. A compilação é local, no Windows. O EXE não está incluído neste ZIP.

## Como utilizar
- Abra seu jogo e volte ao aplicativo (Alt+Tab). Atualize a lista de processos e selecione o executável **real** do jogo, não o launcher. Se não aparecer, atualize novamente; alguns jogos protegidos ou em outra conta não são acessíveis.
- Selecione Safe inicialmente, depois Gaming. Ative Boost e volte ao jogo. Extreme deve ser usado somente depois de comparar as medições: prioridade alta pode causar problemas em alguns jogos; não é garantia de FPS superior.
- Safe: eleva a prioridade para acima do normal, sem rebaixar uma prioridade já maior.
- Gaming: Safe + ativa o plano Alto desempenho se ele estiver disponível + preferência de Modo de Jogo opcional. A preferência pode ser ignorada por algumas versões do Windows ou exigir reinício do jogo. Em notebook, prefira estar conectado à energia; maior consumo e calor podem reduzir desempenho.
- Extreme: prioridade alta (nunca tempo real) + Gaming + reduz a prioridade somente dos processos secundários que você marcou. Não marque processos essenciais, o jogo, launchers, anti-cheat, áudio ou aplicativos que estejam gravando conteúdo importante. O aplicativo não encerra processos nem purga RAM.
- Detecção automática: selecione o .exe real do jogo, marque a opção e mantenha o aplicativo aberto. Safe/Gaming são compatíveis; Extreme exige confirmação manual. Se fechar o jogo, o aplicativo tenta restaurar as alterações. Ao restaurar manualmente, a detecção automática é desligada. Se o jogo reiniciar com outro PID, ele pode ser detectado novamente quando a opção estiver marcada.
- A prioridade é aplicada ao processo selecionado; jogos com vários executáveis podem precisar de seleção correta. Não há alteração de driver, GPU, rede, serviços, antivírus ou anti-cheat. Os atalhos de gráficos e Modo de Jogo abrem as configurações do Windows.
- Se o Windows negar acesso a um ajuste, o log explica o erro. Não tente contornar anti-cheat. Use o modo normal ou, para ajustes legítimos que precisem de elevação, abra o EXE como administrador na mesma conta Windows. Não é obrigatório executar como administrador.

## FPS real e benchmark opcional
Baixe o **PresentMon CLI 2.x** no repositório oficial: https://github.com/GameTechDev/PresentMon/releases . Escolha o executável de console, não o instalador da interface gráfica. Selecione o executável dentro do app; alternativamente coloque-o em `tools\PresentMon.exe` ao lado de main.py ou ao lado do EXE em dist. O PresentMon não está incluído no pacote. Pode exigir privilégios de administrador para captura ETW. A CLI precisa aceitar `--v1_metrics` e os argumentos documentados em https://github.com/GameTechDev/PresentMon/blob/main/README-ConsoleApplication.md . Não há captura/injeção no processo do jogo.

1. Abra um cenário repetível (benchmark interno, treino, mesma rota). Selecione o jogo, deixe o boost desligado e escolha **Antes** por 30 ou 60 segundos. Clique Medir FPS e volte ao jogo imediatamente.
2. Ative o perfil, escolha **Depois** com a mesma duração, repita o cenário e volte ao jogo imediatamente. O app mostra a diferença percentual quando jogo/duração/estado de boost forem compatíveis.
3. Repita algumas vezes: carregamento, temperatura e atividade online podem afetar o resultado. FPS médio é calculado a partir do intervalo entre apresentações de frames (não necessariamente FPS efetivamente exibido); 1% low é 1000 dividido pela média dos 1% maiores intervalos. O swap chain com mais amostras é utilizado. FPS é o resultado da última captura, não um contador/overlay em tempo real. CSVs ficam em `%LOCALAPPDATA%\Renowless\FPSBooster`.

## GTX 1660 Super e outros hardwares
CPU e RAM são monitoradas por psutil. A telemetria GPU é NVIDIA NVML (em caso de múltiplas placas NVIDIA, seleciona a de maior VRAM). Se não for suportada, aparece indisponível. Não são inventados dados.
Para ganho maior quando a GPU já está perto de 100%, reduza sombras, efeitos volumétricos, reflexos e resolução de renderização no próprio jogo. Use FSR ou XeSS caso o jogo e a placa suportem. A GTX 1660 Super não suporta DLSS. Selecione a GPU de alto desempenho nas configurações gráficas do Windows se possuir mais de uma GPU. Se o jogo estiver limitado por CPU, reduza distância de visão e densidade de objetos. Compare FPS e 1% low e mantenha a configuração que funcionar melhor. Evite aplicar planos agressivos quando o hardware já está quente.

## Restauração e segurança
O backup das alterações fica em `%LOCALAPPDATA%\Renowless\FPSBooster\session.json`. Não apague enquanto houver uma sessão pendente. O aplicativo grava o backup antes das mudanças e tenta restaurar ao sair, ao detectar o fim do processo ou na próxima abertura depois de uma interrupção. Se precisar, feche o aplicativo e execute `restaurar.bat`. Alterações externas que não coincidam com o valor aplicado são preservadas. Se houver falha de permissões, tente novamente na mesma conta e com as permissões usadas para ativar. Em caso de corrupção do backup, o aplicativo não o sobrescreve automaticamente; preserve o arquivo e restaure manualmente as configurações do Windows.

## Arquivos
`main.py`: interface, monitoramento, automação e captura. `engine.py`: otimizações reversíveis. `benchmark.py`: análise de CSV. `restore.py`: recuperação independente da interface. `tests`: testes unitários do motor e da métrica. Para executar os testes: `.venv\Scripts\python.exe -m unittest discover -s tests -v`.

Limitações: esta versão não inclui atualizador automático, encerramento de apps, otimização de driver NVIDIA, overlay FPS, nem ajustes de rede. Nenhum ganho específico de FPS é garantido. A execução completa e compilação no Windows precisam ser validadas no computador de destino; os testes unitários simulam o backend e não alteram o sistema.

## Distribuição automática com GitHub Actions (v1.1)
1. Crie um repositório vazio em https://github.com/new (público ou privado; confira a cota de minutos se privado).
2. Extraia o ZIP. Envie o conteúdo da pasta Renowless_FPS_Booster, incluindo `.github/workflows/windows-build.yml` (pasta oculta). Use Git no PowerShell; não é necessário Python no seu PC para a compilação em nuvem.

```powershell
git init
git add .
git commit -m "Renowless FPS Booster v1.1"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/renowless-fps-booster.git
git push -u origin main
git tag v1.1.0
git push origin v1.1.0
```

3. Em Actions, acompanhe Compilar Renowless FPS Booster. Na aba Releases, baixe `RenowlessFPSBooster.exe` (portátil) ou `RenowlessFPSBooster_Setup.exe` (instalador). `SHA256SUMS.txt` permite verificar integridade, não é assinatura digital.
4. Para testar sem publicar, Actions > Compilar Renowless FPS Booster > Run workflow. Baixe o artefato Windows-x64 do run concluído. Tags `v*` publicam automaticamente após os testes. Antes de uma nova versão, atualize a versão em main.py e installer/renowless.iss, faça commit e envie uma nova tag.
5. Antes de atualizar ou desinstalar, restaure as otimizações e feche o aplicativo. O instalador preserva os dados de recuperação em LocalAppData. Os executáveis não são assinados digitalmente e podem gerar aviso do SmartScreen. PresentMon segue separado. Não há atualizador automático dentro do aplicativo nesta versão.

O workflow realiza testes unitários e um teste de inicialização do executável em ambiente isolado. O pacote fonte não contém EXEs compilados; a primeira execução do workflow deve ser conferida.
