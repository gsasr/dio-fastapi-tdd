# Store API | FastAPI com TDD

Catálogo de produtos fictícios do [desafio FastAPI com TDD da DIO](https://web.dio.me/lab/tdd-com-python/learning/4ec6185d-9a0a-427b-b8c4-01a400145f39), com implementação própria a partir do [projeto de referência](https://github.com/digitalinnovationone/store_api). Usa FastAPI, Pydantic, MongoDB com PyMongo e pytest.

## Reproduzir

Com o Docker Desktop em execução, rode na raiz do projeto:

```powershell
docker compose run --build --rm test
docker compose up --build -d api
```

O primeiro comando executa a suíte e inicia o MongoDB quando necessário. Cada teste de integração cria e remove um banco de teste com nome exclusivo. O segundo sobe a API para experimentação pelo [Swagger UI](http://127.0.0.1:8002/docs). O serviço é local e a porta do MongoDB fica dentro da rede do Compose. `docker compose down` encerra os serviços e preserva o volume.

## Contrato

| Operação | Rota | Resultado |
| --- | --- | --- |
| Cadastrar | `POST /products` | `201` com UUID e cabeçalho `Location`. Falha de inserção retorna `500` com mensagem controlada. |
| Listar | `GET /products?min_price=5000&max_price=8000` | `200` com preços estritamente maiores que 5.000 e menores que 8.000. |
| Consultar | `GET /products/{id}` | `200` ou `404`. |
| Atualizar | `PATCH /products/{id}` | `200` ou `404` com mensagem amigável. |
| Excluir | `DELETE /products/{id}` | `204` ou `404`. |

```json
{"name":"Monitor de demonstração","quantity":5,"price":"6500.25","status":true}
```

O preço usa `Decimal` em Python e `Decimal128` no MongoDB para representar centavos com precisão. O `PATCH` atualiza apenas os campos enviados e registra `updated_at` em UTC. O cliente pode informar um `updated_at` com fuso horário. A operação usa uma atualização atômica e devolve `404` quando o ID não existe.

## Ciclo de testes

Os primeiros testes de contrato foram escritos antes dos schemas. A primeira execução falhou porque `store.schemas` ainda não existia. Após implementar os modelos, a mesma suíte passou. A suíte inclui validação de quantidade e centavos, testes unitários dos casos de uso e testes HTTP com MongoDB, incluindo preços exatamente nos limites do filtro.
