"""Run the same 20 synthetic English passages on both installed models."""
import json
import time
from pathlib import Path
from local_model import MODELS
from rewrite import rewrite

SAMPLES = [
"We would like to inform you that your application is currently under review. In the event that we require additional documents, we will contact you by email within 5 working days.",
"It is important to note that the update may reduce delays by up to 20% if caching is enabled.",
"The report was reviewed by Sara before it was sent to Ali.",
"Due to the fact that the server was unavailable, the team was unable to complete the upload.",
"In order to access your account, you must enter the code that was sent to your email.",
"Please be advised that the meeting has been postponed until Friday.",
"We are writing to express our gratitude for your assistance with the project.",
"The purpose of this document is to provide an explanation of the registration process.",
"The team conducted an evaluation of the results and made a decision to continue testing.",
"The feature is currently in the process of being developed by the engineering team.",
"The survey included 120 participants, but only 80 completed every question.",
"The company reported revenue of $25,000 in June and $20,000 in July.",
"The service is not available on weekends unless you have a premium subscription.",
"The update might improve performance, but the team has not tested it on older devices.",
'The manager said "Do not publish the report" before leaving the meeting.',
"Further details can be found at https://example.com/help for your reference.",
"The client paid Sara after Ali approved the invoice.",
"This change applies to new accounts only. Existing accounts will keep their current settings.",
"The battery lasted 8 hours during testing. This does not mean that it will last as long under every workload.",
"The project was delayed because the supplier missed the delivery date. As a result, the team moved the launch to Monday.",
]


def main():
    results = []
    for model in MODELS:
        for index, source in enumerate(SAMPLES, 1):
            started = time.perf_counter()
            result = rewrite(source, model)
            row = dict(model=model, case=index, source=source, **result,
                       seconds=round(time.perf_counter() - started, 2))
            results.append(row)
            Path("benchmark-results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
            print(json.dumps(row), flush=True)


if __name__ == "__main__":
    main()
