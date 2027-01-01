"""NOT RUN. Lines that the K07b and K08b papers say both type checkers refuse."""

from dotmac_core.graph import Graph
from dotmac_core.structure import Owned, Reverse, Tree, check_structures
from outside_catalogue import library, stock
from outside_catalogue.assembly import HERE

copy = stock.Copy
graph = Graph(HERE)

Owned(stock.COPY, by=copy.place, order=copy.position)  # refused: K07b
Owned(stock.COPY, by=copy.book)  # refused: K07b
Tree(stock.COPY, by=copy.book)  # refused: K07b
Reverse(library.PLACE, "copies", stock.COPY, by=copy.book)  # refused: K07b
check_structures([])  # refused: K07b
Graph(())  # refused: K08b
Graph(HERE, may_be_absent={"restore"})  # refused: K08b
graph.pointing_to("library.book")  # refused: K08b
graph.structures  # refused: K08b
