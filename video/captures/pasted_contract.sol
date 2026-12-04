// Pasted during the demo (not one of the six samples).
pragma solidity ^0.4.24;

contract SharedWallet {
    address public owner;
    mapping(address => uint256) public balances;

    constructor() public { owner = msg.sender; }

    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) public {
        require(balances[msg.sender] >= amount);
        msg.sender.call.value(amount)();
        balances[msg.sender] -= amount;
    }

    function sweep(address to) public {
        require(tx.origin == owner);
        to.transfer(address(this).balance);
    }
}
