# Misr · مصر

Egypt's rooftop solar, governorate by governorate, as MCP tools an AI agent can call in Arabic or English.

[![ci](https://github.com/Mustafa-elsherif/misr-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/Mustafa-elsherif/misr-mcp/actions/workflows/ci.yml)
[![security](https://github.com/Mustafa-elsherif/misr-mcp/actions/workflows/security.yml/badge.svg)](https://github.com/Mustafa-elsherif/misr-mcp/actions/workflows/security.yml)
[![licence](https://img.shields.io/badge/licence-MIT-c9801c)](LICENSE)

Ask an agent "how much would three kilowatts of panels make on a roof in Aswan?" and it will usually guess. Misr gives it the answer instead: five years of NASA's hourly weather, simulated hour by hour for a rooftop system at the place where each governorate's people live, checked step by step against pvlib, and served as five read-only tools over the Model Context Protocol.

[**Open the page**](https://mustafa-elsherif.github.io/misr-mcp/) · [Evaluation](docs/evaluation.md) · [Architecture](docs/architecture.md)

![Aswan has the most sun. The New Valley makes the most power.](docs/images/hero.webp)

## How it works

![How it works. NASA weather: Hour by hour for five years, where people live. Sun on the panel: Where it stands, and how much light reaches a tilted roof. Heat: Hot cells make less power. Power: Every step held against pvlib. Five tools: Read-only, in Arabic and English.](docs/diagrams/how-it-works.webp)

## What it found

A kilowatt-peak of panels where Egyptians live makes **1718 kWh a year**, from 1577 to 1857 depending on the governorate.

![The sunniest place does not make the most power. kWh a year from one kilowatt of panels.](docs/diagrams/results.webp)

| Most power | Sunlight, kWh/m² | kWh per kWp | Lost to heat |
|---|---|---|---|
| Al Wadi at Jadid · الوادي الجديد | 2370 | **1857** | 6.1% |
| Janub Sina' · جنوب سيناء | 2284 | **1856** | 5.4% |
| Asyut · أسيوط | 2317 | **1843** | 6.3% |
| Al Bahr al Ahmar · البحر الأحمر | 2311 | **1838** | 5.9% |
| Aswan · أسوان | 2374 | **1822** | 7.9% |
| … | | | |
| Bur Sa`id · بورسعيد | 1968 | **1592** | 5.3% |
| Matruh · مطروح | 1936 | **1588** | 4.1% |
| Ad Daqahliyah · الدقهلية | 1968 | **1577** | 6.2% |

- **The sunniest governorate is not the best for panels.** Aswan gets the most sunlight but loses 7.9% to hot cells, the most anywhere, and ranks 5th. The New Valley and South Sinai make the most.
- **Heat costs 6.2% of a year's output** across the country, up to 10.5% in July.
- **Face south, tilt 25°.** It is the best setting in every governorate; flat costs 6.5%, east 11.2%, west 12.0%.
- **Years are steady:** the best and worst of 2020–2024 differ by a median of 4.2%.

![The governorates shaded by output](docs/images/map.webp)

![Sunlight against power: Aswan below the line, South Sinai above](docs/images/scatter.webp)

## Use it from an agent

```bash
pip install git+https://github.com/Mustafa-elsherif/misr-mcp
misr serve          # MCP over stdio
```

In any MCP client's list of servers:

```json
{"mcpServers": {"misr": {"command": "misr", "args": ["serve"]}}}
```

Or as a container with no network at all: `docker build -t misr . && docker run -i --rm --network none misr`.

| Tool | What it answers |
|---|---|
| `find_governorate` | Matches what was typed, `أسوان`, `Assiut`, `محافظة الإسكندرية`, `EG-C`, to a governorate |
| `rooftop_estimate` | kWh a year and by month for a system of any size, tilt and facing, with the five-year range |
| `compare_governorates` | Ranks governorates by output, heat loss, sunlight or population |
| `heat_by_month` | What hot cells cost in each month |
| `about` | The data, the model and the limits |

![A recorded session: a question in Arabic, a misspelt name, a refused argument](docs/images/session.webp)

From the command line: `misr estimate القاهرة --kwp 3` gives 5,072 kWh a year for three kilowatts facing south in Cairo; `misr compare --sort heat_loss` ranks them all.

<p align="center"><img src="docs/images/phone.webp" width="300" alt="The roof calculator on a phone"></p>

## Built to be safe to connect

- **Read-only and offline.** The server answers from a bundle built ahead of time; it opens no network connection, reads no other file and runs nothing. Every tool is marked read-only.
- **Checked inputs.** Arguments are checked against each tool's schema, with unknown keys, NaN, booleans for numbers and oversized messages refused. A mistake returns an error the agent can read, never a crash.
- **Answers carry their limits.** Every estimate includes its five-year range, its sources and what it leaves out.
- **Reproducible.** The bundle records the SHA-256 of all 135 POWER answers it was built from; a monthly workflow fetches them again and checks the bundle is rebuilt exactly.

## بالعربية

«مصر» خادم MCP يجيب عن سؤال بسيط: كم كيلوواط ساعة تنتجه ألواح شمسية على سطح بيت في كل محافظة من محافظات مصر الـ٢٧؟ حسبنا ذلك ساعةً بساعة من بيانات الطقس لوكالة ناسا (٢٠٢٠–٢٠٢٤) في المكان الذي يسكن فيه الناس فعلًا داخل كل محافظة. النتيجة: كيلوواط واحد من الألواح ينتج في المتوسط 1718 كيلوواط ساعة في السنة. أسوان هي الأكثر شمسًا، لكن الحرارة تأكل 7.9٪ من إنتاجها، فتتقدّم عليها الوادي الجديد وجنوب سيناء. يمكن لأي وكيل ذكاء اصطناعي أن يسأل بالعربية أو الإنجليزية، والإجابات كلها من بيانات محسوبة مسبقًا، بلا اتصال بالإنترنت.

## Credits

Weather: NASA POWER (Langley Research Center). People: High Resolution Settlement Layer, Meta and CIESIN, CC BY 4.0. Boundaries: Natural Earth, public domain. Model checked against pvlib. Photograph: the Aten lintel by The wub, CC BY-SA 4.0. Typefaces: Rakkas, Libre Franklin, Space Mono, SIL OFL. See [CREDITS.md](CREDITS.md).

Code: MIT, Mustafa ElSherif.
