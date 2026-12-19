# Task: answer question

输入（K2）包含 question 与候选 passages（C_q）。
请产出一个 ANSWER 节点并用 answered_by 连接 question。

输出格式：
```json
{"ops":[
  {"op":"add_node","node":{"id":"<answer-id>","type":"ANSWER","status":"answered|unanswerable","text":"...","refusal_reason":"","citations":[{"passage_id":"p...","quote":"..."}]}},
  {"op":"add_edge","edge":{"from":"<question-id>","to":"<answer-id>","type":"answered_by"}}
]}
```
只输出 JSON。
