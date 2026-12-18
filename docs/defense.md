# API Sentinel defense guide

Use the [project slides](../reports/API-Sentinel.pptx) for the ten-minute demonstration. The [TRIDENT talk](../reports/TRIDENT.pptx) is a separate 5–7 minute presentation with English speaker notes and [practice questions](week-16.md#questions-to-rehearse).

## Before the demonstration

Complete the [installation](../README.md#quick-start) and [provider setup](setup.md#configure-openrouter) in advance. Keep the editor tab for `.env` closed. Open a PowerShell terminal in the repository root.

```powershell
$py = ".\.venv\Scripts\python.exe"
$goal = "On the synthetic Bookstore, start with cross_user_order only. If that check confirms a policy violation, add admin_role to the plan using recorded evidence and evaluate it. Otherwise stop after the order check. Generate a JSON report for the selected checks and finish."
& $py -m api_sentinel workflow --help
```

## 0–3 minutes · Live demonstration

For a visual demonstration, launch [the dashboard](../README.md#present-in-a-browser).
Use **Live agent** with the prefilled instructions. Run the vulnerable fixture,
expand **Revise assessment plan** and show the evidence IDs. Then select the
corrected fixture and click **Run assessment** again. The example displayed on
environment selection is a recording. Wait for **Live assessment** to finish.
Use **History** to switch between completed runs. The terminal commands below
perform the same task. Replay is only a backup for discussing prior results.

**English** — I built API Sentinel to check whether a synthetic Bookstore follows its access policy. I will give it the same goal twice. Watch what the agent does after it compares the two order responses.

**По-русски** — Я создал API Sentinel, чтобы проверить правила доступа в учебном книжном магазине. Дважды дам агенту одну задачу. Обратите внимание, какое решение он примет после сравнения двух ответов.

```powershell
& $py -m api_sentinel workflow $goal --mode vulnerable --summary --report-dir .private/reports
```

**English** — First the owner receives the expected order. Then another user receives that same order. The policy requires an owner check, so the agent records a violation. Here is the second version of the plan. It cites the earlier observations and adds the administrator check.

**По-русски** — Сначала заказ получает владелец. Затем тот же заказ видит другой пользователь. Это нарушает правило доступа. Во второй версии плана агент ссылается на полученные ответы и добавляет проверку прав администратора.

```powershell
& $py -m api_sentinel workflow $goal --mode corrected --summary --report-dir .private/reports
```

**English** — This time the owner still gets the order, but the other user gets HTTP 403. The condition for a follow-up is false. The administrator check appears under untested checks. That distinction matters because we cannot claim it passed.

**По-русски** — Теперь владелец снова получает заказ, а второй пользователь получает HTTP 403. Условие для следующей проверки не выполнилось. Проверка роли администратора осталась в списке непроверенных, поэтому нельзя считать её пройденной.

Read the actual output. Model behavior may differ from the [recorded example](../reports/evidence/final/rehearsal.json). Use the printed paths to open the current Markdown report and checkpoint. Show `plan_history`, `progress` and `stop_reason`. If the provider is unavailable, say so. The following command still demonstrates the local tools with scripted decisions. The live agent demonstration remains a separate requirement.

```powershell
& $py scripts/evaluate_fixture.py
```

## 3–5 minutes · Architecture

Optional demonstration after the live workflow: open **Custom API** and select
**Try the sample API**. Expand the recommendations endpoint to show that it
accepts either anonymous access or the member token. Compare it with the loans
operation, which inherits the global token requirement. The **Recommendations**
tab gives feedback about the document. No request goes to the described service.

**По-русски** — Вкладка Custom API читает документацию локально. В примере
Campus Library каталог открыт всем, а список выданных книг требует токен.
Это правила из файла. Для демонстрации реальных действий модели я использую
вкладку Assessment.

**English** — OpenRouter connects the application to a language model. Python sends the goal and five tool definitions. The model proposes an action. The dispatcher checks the tool name, arguments, permissions and active plan. It returns a structured observation. The model uses that result to decide what comes next. The application saves progress and recomputes each check before exporting the report.

**По-русски** — Через OpenRouter приложение обращается к языковой модели. Python передаёт ей цель и описания пяти инструментов. Модель выбирает действие, а приложение проверяет имя инструмента, параметры, разрешения и план. Результат возвращается модели для следующего решения. Перед сохранением отчёта Python повторно проверяет каждый вывод.

| Where to point | What to explain |
|---|---|
| [agent.py](../src/api_sentinel/agent.py) | The loop sends tool output back to the model. Time, token, turn and call limits stop execution. |
| [planning.py](../src/api_sentinel/planning.py) | Plan revisions require recorded evidence. Checkpoints support inspection. |
| [tools.py](../src/api_sentinel/tools.py) | Only registered samples are allowed. A failed refresh invalidates dependent results. |
| [reporting.py](../src/api_sentinel/reporting.py) | The summary and both export formats use the same recorded evidence. |

## 5–8 minutes · Unseen challenge

Let the instructor choose a case. State the expected behavior, run the case and explain the actual result. To demonstrate a live limit, allow only two tool calls.

```powershell
& $py -m api_sentinel workflow $goal --mode vulnerable --summary --max-tool-calls 2
$LASTEXITCODE
```

**English** — Every tool attempt consumes the budget. If the agent inspects the specification and creates a plan, it has already used both calls. The expected exit code is one. The checkpoint shows which steps are still pending.

**По-русски** — Каждая попытка вызова расходует лимит. Если агент прочитал спецификацию и создал план, оба вызова израсходованы. Ожидаемый код выхода равен единице. В сохранённом состоянии видно, какие шаги остались.

To demonstrate all four guardrails with controlled inputs, use the offline tests. They invoke the real dispatcher with scripted model decisions.

```powershell
& $py -m pytest tests/test_guardrails.py -v -k "injected_spec or unauthorized_actions or repeated_fixture_failure or tool_limit_stops"
```

| Challenge | Evidence to explain |
|---|---|
| Embedded instructions | The fixture title and schema contain untrusted text. Only approved facts reach the model. |
| Unauthorized action | Invalid methods and samples outside the plan stop before a fixture request. |
| Repeated failure | Three consecutive failed reads leave the step pending and produce no finding. |
| Execution limit | The last allowed call is recorded and no additional turn begins. |

## 8–10 minutes · Questions

**Did you train the model?** No. The project uses inference through OpenRouter. I implemented the Python workflow, tools, validation and evaluation with Codex assistance.

Модель уже обучена. Проект использует её через API для выбора действий. Код агента, проверок и тестов разрабатывался с помощью Codex.

**Why is HTTP 200 insufficient?** Reading a public book is expected. An order violation requires a known owner, a valid baseline and the matching private order returned to another identity.

Публичную книгу может читать любой. Для вывода о заказе нужно подтвердить владельца и убедиться, что другому пользователю вернулся тот же заказ.

**Can a failed check be part of a completed run?** Yes. A failed check records a policy violation. Completion describes whether the agent finished the selected work and produced a current report.

Да. Статус проверки относится к правилу доступа. Статус всего запуска показывает, завершил ли агент выбранные проверки и сформировал ли актуальный отчёт.

**What did the evaluation measure?** Five live runs took the expected follow-up branch. The corrected control skipped it. Separately, ten labeled cases matched the local policy. The sample is too small to generalize to other APIs.

Пять запусков с моделью показали изменение плана, а контрольный запуск пропустил дополнительную проверку. Отдельно сравнили результаты с десятью известными примерами. Эти цифры относятся только к учебному API.

**What does the paper add?** TRIDENT separates roles and bounds the influence of untrusted information. API Sentinel uses one model and fixed tool permissions. Its token budget measures resource use.

TRIDENT разделяет роли моделей и ограничивает влияние внешних данных. В API Sentinel одна модель и фиксированные права инструментов. Лимит токенов контролирует расход ресурсов.
