// SPDX-License-Identifier: MIT
pragma solidity ^0.9.0;

contract ReputationManager {
    uint256 public constant MAX_REPUTATION = 100;

    address public owner;
    address public registry;

    mapping(address => uint256) public reputation;
    mapping(address => bool) public initialized;

    event RegistryUpdated(address indexed previousRegistry, address indexed newRegistry);
    event ReputationAdjusted(
        address indexed agent,
        uint256 previousReputation,
        uint256 newReputation,
        int256 delta,
        bytes32 indexed reason
    );

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    modifier onlyRegistry() {
        require(msg.sender == registry, "Not registry");
        _;
    }

    constructor() {
        owner = msg.sender;
    }

    function setRegistry(address newRegistry) external onlyOwner {
        require(newRegistry != address(0), "Zero registry");
        address previous = registry;
        registry = newRegistry;
        emit RegistryUpdated(previous, newRegistry);
    }

    function initAgent(address agent, uint256 initialReputation) external onlyRegistry {
        require(agent != address(0), "Zero address");
        uint256 clamped = initialReputation > MAX_REPUTATION ? MAX_REPUTATION : initialReputation;
        reputation[agent] = clamped;
        initialized[agent] = true;
        emit ReputationAdjusted(agent, 0, clamped, int256(clamped), bytes32("INIT"));
    }

    function applyDelta(address agent, int256 delta, bytes32 reason) external onlyRegistry returns (uint256) {
        require(agent != address(0), "Zero address");
        uint256 previous = initialized[agent] ? reputation[agent] : MAX_REPUTATION;
        int256 candidate = int256(previous) + delta;

        uint256 updated;
        if (candidate <= 0) {
            updated = 0;
        } else if (uint256(candidate) > MAX_REPUTATION) {
            updated = MAX_REPUTATION;
        } else {
            updated = uint256(candidate);
        }

        reputation[agent] = updated;
        initialized[agent] = true;
        emit ReputationAdjusted(agent, previous, updated, delta, reason);
        return updated;
    }
}