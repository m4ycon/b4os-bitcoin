#!/usr/bin/env python3
# Copyright (c) 2017-present The Bitcoin Core developers
# Distributed under the MIT software license, see the accompanying
# file COPYING or http://www.opensource.org/licenses/mit-license.php.
"""An example functional test

The module-level docstring should include a high-level description of
what the test is doing. It's the first thing people see when they open
the file and should give the reader information about *what* the test
is testing and *how* it's being tested
"""
# Imports should be in PEP8 ordering (std library first, then third party
# libraries then local imports).
from collections import defaultdict
from decimal import Decimal

# Avoid wildcard * imports
# Use lexicographically sorted multi-line imports
from test_framework.blocktools import (
    create_block,
    create_coinbase,
)
from test_framework.messages import (
    CInv,
    MSG_BLOCK,
)
from test_framework.p2p import (
    P2PInterface,
    msg_block,
    msg_getdata,
    p2p_lock,
)
from test_framework.test_framework import BitcoinTestFramework
from test_framework.util import (
    assert_equal,
    assert_greater_than,
    assert_not_equal,
    assert_raises_message,
    assert_raises_rpc_error,
)

# P2PInterface is a class containing callbacks to be executed when a P2P
# message is received from the node-under-test. Subclass P2PInterface and
# override the on_*() methods if you need custom behaviour.
class BaseNode(P2PInterface):
    def __init__(self):
        """Initialize the P2PInterface

        Used to initialize custom properties for the Node that aren't
        included by default in the base class. Be aware that the P2PInterface
        base class already stores a counter for each P2P message type and the
        last received message of each type, which should be sufficient for the
        needs of most tests.

        Call super().__init__() first for standard initialization and then
        initialize custom properties."""
        super().__init__()
        # Stores a dictionary of all blocks received
        self.block_receive_map = defaultdict(int)

    def on_block(self, message):
        """Override the standard on_block callback

        Store the hash of a received block in the dictionary."""
        self.block_receive_map[message.block.hash_int] += 1

    def on_inv(self, message):
        """Override the standard on_inv callback"""
        pass

def custom_function():
    """Do some custom behaviour

    If this function is more generally useful for other tests, consider
    moving it to a module in test_framework."""
    # self.log.info("running custom_function")  # Oops! Can't run self.log outside the BitcoinTestFramework
    pass


class WalletRpcBasics(BitcoinTestFramework):
    # Each functional test is a subclass of the BitcoinTestFramework class.

    # Override the set_test_params(), skip_test_if_missing_module(), add_options(), setup_chain(), setup_network()
    # and setup_nodes() methods to customize the test setup as required.

    def set_test_params(self):
        self.setup_clean_chain = True
        self.num_nodes = 2
        self.extra_args = [[], ["-logips"], ]

    def skip_test_if_missing_module(self):
        self.skip_if_no_wallet()

    def setup_network(self):
        self.setup_nodes()
        self.connect_nodes(0, 1)
        self.sync_all(self.nodes[0:2])

    def run_test(self):
        wallets = []
        for n in self.nodes:
            n.createwallet(f"node{n.index}_wallet")
            wallets.append(n.get_wallet_rpc(f"node{n.index}_wallet"))

        addr0 = wallets[0].getnewaddress()
        self.generatetoaddress(self.nodes[0], 101, addr0)

        assert_equal(wallets[0].getbalance(), 50)

        addr1 = wallets[1].getnewaddress()
        tx1 = wallets[0].sendtoaddress(addr1, 1)

        self.sync_mempools()

        assert_not_equal(self.nodes[0].getmempoolentry(tx1), None)
        assert_not_equal(self.nodes[1].getmempoolentry(tx1), None)
        assert_greater_than(0, wallets[0].getbalance() - 49) # 49 > b == 0 > b - 49

        self.generatetoaddress(self.nodes[0], 1, addr0)

        # leaves mempool
        assert_raises_rpc_error(-5, 'Transaction not in mempool', self.nodes[0].getmempoolentry, tx1)
        assert_raises_rpc_error(-5, 'Transaction not in mempool', self.nodes[1].getmempoolentry, tx1)

        assert_equal(wallets[1].getbalance(), 1)




if __name__ == '__main__':
    WalletRpcBasics(__file__).main()
