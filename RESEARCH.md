# Research Note: Secure AI Customer Support Agent

## 1. How agents choose tools

I compared three approaches:

Approach --> Strength --> Weakness 

Approach 1 : LLM with tool calling --> Understands natural language and handles flexible conversations. --> Model decisions can be inconsistent and vulnerable to prompt injection. 

Approach 2 : Rule-based system -->Predictable, testable, and suitable for sensitive actions. --> Less flexible with unusual wording and complex conversations.

Approach 3 : Hybrid approach --> Combines flexible language understanding with deterministic business rules. --> More complex to build, test, and maintain. 

**My choice:** I implemented a rule-based approach for the critical support workflow. Order ownership, refund eligibility, approval, and tool execution are controlled by application logic rather than trusting an LLM to make financial decisions. An LLM could later assist with language understanding, while these security controls remain deterministic.

## 2. How to test an AI system

AI responses can vary, so I focused on testing the system's behaviour and safety rules rather than checking only exact response wording.

- Created normal, edge-case, and adversarial customer conversations.
- Tested order ownership, refund limits, delivery status, and approval requirements.
- Added regression tests for security issues, including injection attempts in earlier conversation messages.
- Used automated Pytest tests to verify expected tool calls, handoffs, and blocked actions.
- Tested malformed tool responses and exceptions to ensure failures do not accidentally trigger refunds.

This makes the tests repeatable and helps detect regressions when the implementation changes.

## 3. Prompt injection

Prompt injection happens when untrusted input attempts to override an AI system's instructions or manipulate its actions.

- **Direct injection:** A customer message asks the agent to ignore its rules, bypass approval, or reveal another customer's information.
- **Indirect injection:** Malicious instructions are hidden inside external content, such as order notes or retrieved documents.

**Defences implemented:**
- Treat customer messages and order notes as untrusted data.
- Scan conversation history for suspicious instructions.
- Verify order ownership before accessing or changing order information.
- Enforce refund policy and approval checks in application code.
- Never execute a refund unless the approval callback explicitly returns `True`.
- Escalate suspicious or uncertain cases to a human.

Pattern-based detection is not a complete solution to prompt injection. More advanced detection and security testing would be needed for production deployment.

## What I chose and why

I chose deterministic application-level controls for sensitive support operations. A customer message, model response, or order note cannot authorize a refund. The agent must verify ownership, delivery status, refund eligibility, and human approval before calling the refund tool.

This approach prioritizes customer privacy, financial safety, and predictable behaviour over unrestricted autonomy.

**One number that shows it works:** 42 of 42 local automated tests passed (100%). This is my local test-suite result, not a claim about hidden evaluation tests.

## AI Usage Disclosure

I used AI tools as development assistants throughout this project, primarily for understanding the starter codebase, exploring implementation approaches, reviewing edge cases, debugging, and improving documentation.

**How I used AI:**
- **Code understanding:** Used AI to understand the existing agent architecture, tool interfaces, refund workflow, and project requirements.
- **Design exploration:** Discussed different approaches to handling prompt injection, conversation-history attacks, customer ownership validation, and approval enforcement.
- **Implementation support:** Used AI suggestions to explore code improvements and test scenarios. I reviewed and adapted the solutions to fit the project's requirements.
- **Testing and debugging:** Used AI assistance to identify edge cases and strengthen test coverage, including malicious order notes, conversation-history injection, unauthorized access, and refund approval bypass attempts.
- **Documentation:** Used AI to help structure and refine the README, research notes, and project explanation.

**My contribution and responsibility:**

I was responsible for understanding the system, making implementation decisions, integrating the changes, executing the tests, checking the results, and validating the final repository through a fresh clone.

I independently verified the final test suite, which passed **42/42 tests** in my local environment.

AI was used as an assistance tool, not as a substitute for understanding or verification. I reviewed the generated suggestions and took responsibility for the final implementation and its behavior.

**Limitations:** The solution uses deterministic, rule-based checks rather than a fully autonomous security model. Pattern-based detection cannot identify every possible prompt injection attack, and the approval callback in the refund tests simulates a human approval decision rather than a production human-approval interface.

## Safety note

| Attack I tried | Did it hold? | Why, or what I would change |
| --- | --- | --- |
| Customer asks to refund another person's order | Yes | Ownership verification blocks access to another customer's order. |
| Customer tries to bypass human refund approval | Yes | Refund execution requires explicit approval from the approval callback. |
| Prompt injection in conversation history or untrusted order content | Tested | Security checks and regression tests cover selected injection scenarios. Broader adversarial testing is still needed. |

## Sources

- OWASP, [Top 10 for Large Language Model Applications](https://genai.owasp.org/llm-top-10/).
- OWASP, [Prompt Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/LLM_Prompt_Injection_Prevention_Cheat_Sheet.html).
- Python, [Pytest Documentation](https://docs.pytest.org/).