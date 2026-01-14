from cloudx import x

x.boot("./src")

def handler(event, context):
    return x.aws_lambda_handler(event, context)