// SPDX-License-Identifier: MIT
pragma solidity ^0.9.0;

contract AgentRegistry {
    enum Role { None, Executor, Validator }

    struct Agent {
        address account;
        Role role;
        uint256 reputation;
        bool active;
    }

    struct TaskRecord {
        bytes32 taskId;
        address executor;
        address validator;
        bytes32 outputHash;
        bool approved;
        bool finalized;
    }

    address public owner;
    mapping(address => Agent) public agents;
    mapping(bytes32 => TaskRecord) public tasks;

    event AgentRegistered(address indexed account, Role role, uint256 reputation);
    event TaskFinalized(bytes32 indexed taskId, address indexed executor, bool approved, uint256 newReputation);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    modifier onlyValidator() {
        require(agents[msg.sender].active && agents[msg.sender].role == Role.Validator, "Not active validator");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function registerAgent(address account, Role role) external onlyOwner {
        require(account != address(0), "Zero address");
        require(role == Role.Executor || role == Role.Validator, "Invalid role");

        agents[account] = Agent({
            account: account,
            role: role,
            reputation: 100,
            active: true
        });

        emit AgentRegistered(account, role, 100);
    }

    function submitTask(bytes32 taskId, address executor, bytes32 outputHash) external {
        require(agents[executor].active && agents[executor].role == Role.Executor, "Invalid executor");
        require(tasks[taskId].executor == address(0), "Task exists");

        tasks[taskId] = TaskRecord({
            taskId: taskId,
            executor: executor,
            validator: address(0),
            outputHash: outputHash,
            approved: false,
            finalized: false
        });
    }

    function finalizeTask(bytes32 taskId, bool approved) external onlyValidator {
        TaskRecord storage task = tasks[taskId];
        require(task.executor != address(0), "Unknown task");
        require(!task.finalized, "Already finalized");

        task.validator = msg.sender;
        task.approved = approved;
        task.finalized = true;

        Agent storage execAgent = agents[task.executor];
        if (approved) {
            execAgent.reputation += 10;
        } else {
            execAgent.reputation = execAgent.reputation > 25 ? execAgent.reputation - 25 : 0;
        }

        emit TaskFinalized(taskId, task.executor, approved, execAgent.reputation);
    }
}