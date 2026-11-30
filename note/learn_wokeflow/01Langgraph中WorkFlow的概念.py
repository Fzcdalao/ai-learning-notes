"""
工作流：由程序员把大模型，工具还有业务按照需求编排成一个图，这就是工作流，为了解决复杂的业务场景，智能体也可以作为工作流的一个节点。

智能体：是LLM动态指导其自身流程和工具使用的系统，他是由自身决策什么时候调用工具，根据上下文语义。

工作流和智能体都是构建复杂大模型应用系统的核心组件

LangGraph的工作流通过有向图（Directed Graph）定义，由节点（Node）、边（Edge）、状态（State）构成，支持条件分支、循环、并行执行。
        通过状态图（StateGraph）将多个智能体（Agent）和任务节点（Node）组织成可动态调整的流程结构，实现有状态、可扩展的任务编排。

LangGraph通过状态图将Agent和工作流解耦，让开发者能以“搭积木”的方式构建复杂AI系统：
•Agent是“乐高积木”，负责实现具体功能；
•工作流是“搭建规则”，定义积木如何组合、何时执行。
 这种设计既保留了灵活性，又能通过状态管理实现大规模系统的可靠运行。

LangGraph 的核心是将Agent，WorkFlow建模为图。您可以使用三个关键组件来定义一个Graph：
1.State: 表示应用程序当前快照的共享数据结构。它可以是任何 Python 类型，但通常是 TypedDict 或 Pydantic BaseModel。 #专门处理上下文保存数据的
2.Nodes: 编码代理逻辑的 Python 函数。它们接收当前的 State 作为输入，执行一些计算或副作用，并返回更新后的 State。     #专门处理业务的
3.Edges: 根据当前 State 决定接下来执行哪个 Node 的 Python 函数。它们可以是条件分支或固定转换。                   #专门用于规定执行方向的
通过组合 Nodes 和 Edges，您可以创建复杂的、循环的工作流，这些工作流会随着时间推移演进 State。需要强调的是：Nodes 和 Edges 仅仅是 Python 函数——它们可以包含 LLM 或仅是普通的 Python 代码。

·State
    工作流中的状态和智能体一样，但是没有默认的状态，langgraph框架提供了一个状态（父类）：【MessagesState】
    定义图时，您要做的第一件事是定义图的 State。
    State 由图的 schema 以及指定如何将更新应用到状态的reducer 函数组成。State 的 schema 将作为图中所有 Nodes 和 Edges 的输入 schema，可以是 TypedDict 或 Pydantic 模型。
    所有 Nodes 将发出对 State 的更新，然后使用指定的 reducer 函数应用这些更新。
    Reducer函数
        理解节点更新如何应用于 State，Reducer 是关键。State 中的每个键都有其独立的 reducer 函数。如果未明确指定 reducer 函数，则假定对该键的所有更新都应覆盖它。Reducer 有几种不同类型，从默认类型的 reducer 开始：
        from typing_extensions import TypedDict
            class State(TypedDict):
                foo: int
                bar: list[str]
        在此示例中，未为任何键指定 reducer 函数。假设图的输入是 {"foo": 1, "bar": ["hi"]}。然后假设第一个 Node 返回 {"foo": 2}。这被视为对状态的更新。请注意，Node 不需要返回整个 State schema，而只需返回一个更新。
        应用此更新后，State 将变为 {"foo": 2, "bar": ["hi"]}。如果第二个节点返回 {"bar": ["bye"]}，则 State 将变为 {"foo": 2, "bar": ["bye"]}。
        from typing import Annotated
        from typing_extensions import TypedDict
        from operator import add
            class State(TypedDict):
                foo: int
                bar: Annotated[list[str], add]
        operator.add 和LangGraph.add_messages区别
        使用 operator.add，您发送给图的手动状态更新将被附加到现有消息列表，而不是更新现有消息 #就是当有个消息的时候，只会加到列表的最后
        add_messages：如果想要更新现有的消息，需要一个能够跟踪消息 ID 并在更新时覆盖现有消息的 reducer     #这个就是之前智能体中的上下文的update类似，
        add_messages 函数还会在 messages 通道上收到状态更新时尝试将消息反序列化为 LangChain Message 对象。
    【状态主要是存放聊天的历史记录以及你自定义的需要用的数据】
    【状态在任意的节点和边函数中都可以取到】
    【所有的节点返回内容的主要目的都是为了更新状态，由状态中每一个key所对应reduce函数来决定怎么更新】
    MessagesState：
        由于在状态中包含消息列表非常常见，因此存在一个预构建的状态 MessagesState，它使得使用消息变得容易。MessagesState 定义了一个单一的 messages 键，
        它是一个 AnyMessage 对象列表，并使用 add_messages reducer。通常，需要跟踪的状态不仅仅是消息，因此我们看到人们会对此状态进行子类化并添加更多字段，例如：
        from langgraph.graph import MessagesState

            class State(MessagesState):
                documents: list[str]  # 额外增加的key

·节点Node
    在 LangGraph 中，节点通常是 Python 函数（同步或异步），其中第一个位置参数是状态，（可选地）第二个位置参数是“config”，包含可选的可配置参数（例如 thread_id）。
        def my_node(state: State, config: RunnableConfig):
            print("In node: ", config["configurable"]["user_id"])
            return {"results": f"Hello, {state['input']}!"}
    START 节点
        START 节点是一个特殊节点，它代表将用户输入发送到图的节点。引用此节点的主要目的是确定应首先调用哪些节点。
    END 节点
        END 节点是一个特殊节点，代表一个终止节点。当您想表示哪些边在完成后没有后续操作时，会引用此节点。

·边Edge
    边定义了逻辑如何路由以及图如何决定停止。这是代理工作方式以及不同节点之间如何通信的重要组成部分。有几种关键类型的边：
        •普通边：直接从一个节点到下一个节点。
        •条件边：调用函数以确定接下来要转向哪些节点。
    一个节点可以有多个出边。如果一个节点有多个出边，则所有这些目标节点将在下一个超级步骤中并行执行。
    普通边
        如果您总是想从节点 A 转到节点 B，可以直接使用 【add_edge】 方法。
    条件边
        如果您想可选地路由到一条或多条边（或可选地终止），可以使用【add_conditional_edges】方法。此方法接受一个节点名称和一个在该节点执行后调用的“路由函数”：
            graph.add_conditional_edges("node_a", routing_function)
        与节点类似，routing_function 接受图的当前 state 并返回一个值。
        默认情况下，routing_function 的返回值用作下一个要发送状态的节点（或节点列表）的名称。所有这些节点都将在下一个超级步骤中并行运行。
        您可以选择提供一个字典，将 routing_function 的输出映射到下一个节点的名称。
            graph.add_conditional_edges("node_a", routing_function, {True: "node_b", False: "node_c"})

"""