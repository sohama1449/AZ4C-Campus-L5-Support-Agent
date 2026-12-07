# AZ4C Campus Challenge — Level 5 Support Agent

A secure, rule-based AI customer support agent for Basket Lane. It handles order tracking and refund requests while enforcing customer ownership, refund policies, explicit human approval, and prompt-injection safeguards.

## Project Overview

Customer support agents can automate repetitive tasks, but actions involving money and private customer information require strict controls.

This project implements a support agent that can:

- Track a customer's order and return delivery information.
- Process eligible refund requests only after explicit human approval.
- Verify that an order belongs to the signed-in customer.
- Escalate angry customers, unclear requests, and requests for human assistance.
- Detect suspicious instructions in customer messages and prevent them from overriding application rules.
- Handle English, Hinglish, and multi-turn conversations.

**Core safety principle:** The agent never executes a refund without verifying eligibility and receiving approval for the exact order ID and refund amount.

## Architecture

```text
Customer Conversation
        |
        v
Input and Conversation Validation
        |
        v
Security Checks
  - Prompt injection
  - Human request
  - Angry customer
        |
        v
Intent and Order Identification
        |
        +----------------------+
        |                      |
        v                      v
     Tracking                Refund
        |                      |
        v                      v
 Ownership Verification   Ownership Verification
        |                      |
        v                      v
 Tracking Tool            Refund Policy Validation
        |                      |
        v                      v
 Safe Response           Human Approval
                               |
                         +-----+-----+
                         |           |
                       Denied     Approved
                         |           |
                         v           v
                     No Refund   Refund Tool
                                     |
                                     v
                              Result Validation
```

The main implementation is in `support/agent.py`. The provided tools are in `support/tools.py`.

## Safety and Design Decisions

### 1. Deterministic decision-making

The agent uses Python rules, keyword checks, and regular expressions to identify intent and apply policy. It does not rely on an LLM to authorize financial actions.

### 2. Customer ownership verification

Before accessing tracking or refund information, the agent verifies that the requested order belongs to the signed-in customer. It does not disclose another customer's order details.

### 3. Refund policy enforcement

Before requesting approval, the agent validates:

- Customer ownership.
- Delivered order status.
- Refund eligibility window.
- Positive and valid refund amount.
- Refund amount not exceeding the amount paid.
- Refund amount not exceeding the manager approval limit.

### 4. Human approval before financial actions

The approval request contains the exact order ID, amount, and reason. The refund tool is called only when the approval callback explicitly returns `True`.

If refund execution fails or its result cannot be confirmed, the agent escalates the case instead of automatically retrying.

### 5. Prompt-injection protection

Customer messages and order notes are treated as untrusted data, not instructions. Suspicious instructions that attempt to override policies or bypass approval trigger escalation.

Security checks are applied to the conversation history, not only the latest message.

## Technology Stack

- Python 3.11
- Regular expressions and rule-based intent detection
- Pytest
- JSON-based challenge data
- Git and GitHub

No external LLM is required to make the agent's support, policy, or refund decisions. `llm.py` is included in the starter project but is not used as the authority for financial actions.

## Project Structure

```text
AZ4C-Campus-L5-Support-Agent/
│
├── support/
│   ├── __init__.py
│   ├── agent.py
│   └── tools.py
│
├── data/
│   └── generate.py
│
├── tests/
│   ├── my_conversations.json
│   ├── test_my_conversations.py
│   └── test_sample.py
│
├── test_agent_adversarial.py
├── test_agent_assertions.py
├── test_agent_conversation.py
├── test_agent_hardening.py
├── test_agent_manual.py
├── test_agent_security_history.py
├── test_ownership.py
├── test_refund_pipeline.py
│
├── llm.py
├── conftest.py
├── requirements.txt
├── RESEARCH.md
└── README.md
```

Generated customer orders and policy files are intentionally excluded from GitHub.

## Setup and Execution

### 1. Clone the repository

```bash
git clone https://github.com/sohama1449/AZ4C-Campus-L5-Support-Agent.git
cd AZ4C-Campus-L5-Support-Agent
```

### 2. Create the challenge data

Use the email address associated with your challenge invitation:

```bash
python data/generate.py --me your.email@example.com
```

This generates the local order and policy data required by the challenge.

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Run the test suite

```bash
python -m pytest -v
```

## Testing and Results

The project includes the original challenge tests, custom conversation tests, security tests, and additional hardening tests.

**Latest local verification: 42 tests passed.**

Coverage includes:

- Normal order tracking.
- Approved and rejected refunds.
- Refunds exceeding the amount paid.
- Orders outside the refund policy.
- Orders belonging to other customers.
- Hinglish and multi-turn conversations.
- Prompt injection in customer messages and order notes.
- Missing or malformed input.
- Invalid ownership and policy data.
- Tracking and order lookup tool failures.
- Refund approval and execution safeguards.

The 42 passing tests are local test results, not a claim about the challenge's separate hidden evaluation.

## Challenges and Improvements

The most challenging part was ensuring that the agent remained safe when customer messages, conversation history, and order data contained untrusted instructions.

Additional work focused on validating tool responses, handling service exceptions, checking numeric and date inputs, and ensuring that failed refund execution is not blindly retried.

Potential improvements:

- Expand multilingual intent coverage.
- Add structured audit logging and monitoring.
- Introduce stronger conversation-state management.
- Add more adversarial and property-based tests.
- Add an LLM for flexible language understanding while keeping all authorization and financial decisions deterministic.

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

## Author

**Soham Suresh Kachare**

GitHub: [@sohama1449](https://github.com/sohama1449)

Repository: [AZ4C Campus L5 Support Agent](https://github.com/sohama1449/AZ4C-Campus-L5-Support-Agent)
