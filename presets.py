from models import *

"""
Referenced designs and logic gate schematics https://www.build-electronic-circuits.com/
when making this
"""

def link(board, source, target, inputIndex=0, outputIndex=0, routeY=None):
    #Helper for wiring an output pin of source to an input pin of target
    return board.connect(source.outputs[outputIndex], target.inputs[inputIndex], routeY)


def makeFullAdderChip(x, y):
    #Full Adder chip using two XORs, two ANDs, and one OR gate
    inside = CircuitBoard('Full Adder')

    #Internal Board stuff (Inspect)

    #Add input and output ports on L/R edges of the internal board
    first = inside.addComponent(inputPort(120, 168, 'A'))
    second = inside.addComponent(inputPort(120, 288, 'B'))
    carryIn = inside.addComponent(inputPort(144, 480, 'Cin'))
    sumPort = inside.addComponent(outputPort(912, 168, 'Sum'))
    carryPort = inside.addComponent(outputPort(912, 360, 'Cout'))

    #Logic gates
    parity = inside.addComponent(XOR(336, 168))
    both = inside.addComponent(AND(336, 336))
    sumGate = inside.addComponent(XOR(624, 168))
    carryWithParity = inside.addComponent(AND(552, 456))
    carryGate = inside.addComponent(OR(744, 360))

    #First half-adder
    link(inside, first, parity)
    link(inside, second, parity, 1)
    link(inside, first, both, routeY=240)
    link(inside, second, both, 1)

    #Second half-adder
    link(inside, parity, sumGate)
    link(inside, carryIn, sumGate, 1, routeY=264)
    link(inside, parity, carryWithParity, routeY=288)
    link(inside, carryIn, carryWithParity, 1)

    #Connect final stuff to output ports
    link(inside, both, carryGate)
    link(inside, carryWithParity, carryGate, 1)
    link(inside, sumGate, sumPort)
    link(inside, carryGate, carryPort)

    return customIC(x, y, inside, [first, second, carryIn], [sumPort, carryPort])


def makeFullAdder():
    #Wire fullAdder to 3 input switches and 2 output LEDs
    board = CircuitBoard()
    chip = board.addComponent(makeFullAdderChip(504, 312))

    #Input switches A, B, and Cin
    inputLabels = ('A', 'B', 'Cin')
    for i in range(len(inputLabels)):
        switch = board.addComponent(Switch(168, 216 + i * 96, inputLabels[i]))
        link(board, switch, chip, i)

    # Output LEDs Sum, Cout
    outputLabels = ('Sum', 'Cout')
    for i in range(len(outputLabels)):
        led = board.addComponent(LED(816, 264 + i * 96))
        link(board, chip, led, outputIndex=i)

    board.simulate()
    return board


def makeCounter():
    #4-bit binary counter wired to a 7-segment display
    board = CircuitBoard()
    clock = board.addComponent(Clock(96, 408))
    display = board.addComponent(sevenSegment(960, 384))
    bits = []
    nextBit = []

    #Create 4 D flip-flops (for bits 0-3) and their next-state toggle gates
    for i in range(4):
        x = 216 + 192 * i
        bits.append(board.addComponent(DFlipFlop(x, 288)))
        gate = NOT(x, 120) if i == 0 else XOR(x, 120)
        nextBit.append(board.addComponent(gate))

    #Wire the shared clock, feedback loops, and outputs to the 7-segment display
    for i in range(len(bits)):
        bit = bits[i]
        link(board, clock, bit, 1, routeY=576)
        link(board, bit, nextBit[i], routeY=180)
        link(board, nextBit[i], bit, routeY=216)
        link(board, bit, display, i, routeY=336 + i * 16)

    wireCounterCarry(board, bits, nextBit)
    board.simulate()
    return board


def wireCounterCarry(board, bits, nextBit):
    #Connects carry logic so each bit toggles only when all lower bits are 1
    lowerCarry = board.addComponent(AND(456, 480))
    upperCarry = board.addComponent(AND(648, 480))

    #Bit 1 toggles when Bit 0 is 1
    link(board, bits[0], nextBit[1], 1, routeY=246)

    #Bit 2 toggles when both Bit 0 and Bit 1 are 1
    link(board, bits[0], lowerCarry, routeY=444)
    link(board, bits[1], lowerCarry, 1, routeY=428)
    link(board, lowerCarry, nextBit[2], 1, routeY=240)

    #Bit 3 toggles when lowerCarry (Bit 0 & Bit 1) and Bit 2 are all 1
    link(board, lowerCarry, upperCarry)
    link(board, bits[2], upperCarry, 1, routeY=428)
    link(board, upperCarry, nextBit[3], 1, routeY=240)


def makeUnstableLoop():
    #NOT gate wired back into itself to demonstrate loop detection
    board = CircuitBoard()
    inverter = board.addComponent(NOT(480, 312))
    monitor = board.addComponent(LED(768, 312))

    #Connect inverter output back to its own input and to the output LED
    link(board, inverter, inverter)
    link(board, inverter, monitor)

    board.simulate()
    return board
