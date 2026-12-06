# Mental Skills Playground - Premortem

## Failure Modes

| Failure mode | Probability | Impact | Early warning | Mitigation |
|---|---:|---:|---|---|
| User knows scenarios are artificial and does not respond naturally | Medium | Medium | Responses become performative | Frame scenarios as drills; measure reflection and transfer, not realism alone |
| Product feels like therapy in disguise | Medium | High | User avoids sessions or says it feels clinical | Use game language, short drills, non-diagnostic wording |
| GPT talks too much | High | High | Long explanations before user action | Instruction: one prompt at a time, one micro-skill only |
| Scores do not measure real ability | High | Medium | Metrics fluctuate without transfer | Present scores as training indicators; add field observations |
| Controlled stress becomes annoying | Medium | High | Stop events increase, negative feedback | Cap intensity, cooldown, user stop, adaptive decrease |
| System makes psychological conclusions from weak data | Medium | High | GPT says "you are improving" too strongly | Backend generates cautious trend language only from thresholds |
| Memory grows until context is unmanageable | High | High | GPT receives long summaries | Layered memory; current context packet only |
| Multi-user data mixes | Low | Critical | Wrong user's facts appear | User-scoped DB keys, auth, tests, audit logs |
| Too much dependence on LLM | High | High | LLM picks difficulty or invents scores | Deterministic decision engine |
| Custom GPT limits block key flows | Medium | High | Need notifications/background jobs | Move field mode to app/backend |
| Novelty fades after week one | Medium | Medium | Session frequency drops | Progressive unlocks, varied scenario templates, transfer goals |
| User learns to beat drills instead of transfer skills | Medium | Medium | Great drill scores, no field use | Add real-life observations and transfer check-ins |

