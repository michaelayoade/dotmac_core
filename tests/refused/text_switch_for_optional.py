from dotmac_core.text_field import TextField

name = TextField(required=False, max_length=5)  # expect-mypy: call-arg expect-pyright: reportCallIssue
