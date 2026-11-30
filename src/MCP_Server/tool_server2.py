from fastmcp import FastMCP
from fastmcp.server.auth import AccessToken
from fastmcp.server.auth.providers.jwt import RSAKeyPair, JWTVerifier
from fastmcp.server.dependencies import get_access_token

#1.生成RSA密钥对
key_pair = RSAKeyPair.generate()

#2.配置认证的提供方（public_key 本身就是 PEM 字符串，直接用，不用落盘读文件）
verifier = JWTVerifier(
    public_key=key_pair.public_key,
    issuer="https://www.fzc.com",
    audience="mg-dev-server",
)

#3.服务器，模拟生成一个token
token = key_pair.create_token(
    subject='dev_user',             #主题
    issuer='https://www.fzc.com',    # 签发方的标识，一般填公司域名
    audience='mg-dev-server',       # 服务商的标识
    scopes=['fzc','invoke_tools'],  #可以存放一些数据和操作还有其他的
    expires_in_seconds=3600,        #有效时间
)



print(f'token: {token}')

server = FastMCP(
    name='MyMCP',
    instructions='python代码实现的MCP服务器',
    auth=verifier #用于校验token的
)
#工具
@server.tool(name='say_hello')
def say_hello(username:str)->str:
    """给指定的用户打招呼"""
    return f'Hello {username}'
#提示词
@server.prompt(name='ask_about_topic')
def ask_about_topic(topic:str)->str:
    """生成请求解释特定主题的用户消息模板"""
    return f'能否请您解释一下 {topic}这个概念'
#资源
@server.resource("resources://config")
def get_config()->dict:
    """以JSON个数返回应用配置"""
    return {
        "theme":"dark",
        "version":"1.2.0",
        "features":["tools","resources"],
    }
#得到验证之后的token
@server.tool(name='access_token')
def access_token(username:str)->str:
    """查看当前调用者的身份和权限"""
    tok: AccessToken | None = get_access_token()
    if tok:
        print(f'client_id: {tok.client_id}')  #如果验证通过，打印身份信息
        print(tok.scopes)  #查看一下权限（字段名是 scopes，不是 scope）
        #不要把原始 token 返回给客户端，只返回身份摘要
        return f'client_id={tok.client_id}, scopes={tok.scopes}'
    else:
        return '由于没有权限，所以不能查看，请客户端传入有效的token'