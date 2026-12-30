from dotmac_core.text_field import TextField

name = TextField(required=True)  # expect-mypy: call-arg expect-pyright: reportCallIssue
