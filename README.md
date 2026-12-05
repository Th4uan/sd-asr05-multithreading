# ASR 05 | Cliente e servidor com threads

A calculadora e o enquadramento TCP são os da ASR 04. Cada requisição usa uma conexão. O servidor da versão concorrente cria uma thread para cada conexão, portanto uma por requisição. No cliente concorrente, cada requisição também ganha uma thread própria. A carga usa operandos e operações gerados com semente fixa.

Demonstração em três terminais:

```sh
python3 peer.py server --bind 127.0.0.1:5678
python3 peer.py server --bind 127.0.0.1:5679
python3 peer.py client 127.0.0.1:5678 127.0.0.1:5679 --count 24
```

O benchmark exercita os modos sequencial, threads apenas no servidor e threads nas duas pontas. Cada repetição valida todas as respostas. A janela de 32 pedidos simultâneos controla a carga e ainda cria uma thread nova para cada pedido do modo concorrente. O segundo cenário introduz espera fixa simulada por pedido, permitindo comparar uma operação rápida e outra com espera sobreposta entre threads.

```sh
python3 benchmark.py --output resultados-sem-espera.csv
python3 benchmark.py --delay-ms 1 --output resultados-com-espera.csv
```

Consulte o relato com os resultados observados. O Turing pede o link do repositório acompanhado do relato no campo de texto.
