class Pin:
    # Connection point holding T/F signal
    def __init__(self, parent, kind, relX, relY, label=''):
        self.parent = parent
        self.kind = kind
        self.relX = relX
        self.relY = relY
        self.label = label
        self.state = None
        self.wires = []

    def getAbsPos(self):
        return (self.parent.x + self.relX, self.parent.y + self.relY)


class Component:
    # Base class for more complex circuit stuff
    def __init__(self, x, y, name, inputs=(), outputs=(), width=76, height=54):
        self.x = x
        self.y = y
        self.name = name
        self.width = width
        self.height = height
        self.inputs = self.makePins('in', inputs, -width / 2 - 12)
        self.outputs = self.makePins('out', outputs, width / 2 + 12)
        self.pins = self.inputs + self.outputs

    def makePins(self, kind, labels, relX):
        # should return list of pins
        pins = []
        for i in range(len(labels)):
            relY = (i - (len(labels) - 1) / 2) * 20  # Spacing
            pins.append(Pin(self, kind, relX, relY, labels[i]))

        return pins

    def evaluate(self):
        # DO NOT EDIT
        # update this in later subclasses
        pass


class Switch(Component):
    # Manually toggle between T/F (clicking)
    # Also should only have 1 pin in output

    def __init__(self, x, y, name='Switch'):
        super().__init__(x, y, name, outputs=('',))
        self.outputs[0].state = False

    def toggle(self):
        self.outputs[0].state = True if self.outputs[0].state == False else False


class Clock(Component):
    # Alternates between T/F
    # Also only one output pin

    def __init__(self, x, y, name='Clock', period=24):
        super().__init__(x, y, name, outputs=('',))
        self.outputs[0].state = False
        self.period = period
        self.elapsedTime = 0

    def tick(self):
        self.elapsedTime += 1
        if self.elapsedTime >= self.period:
            self.outputs[0].state = True if self.outputs[0].state == False else False
            self.elapsedTime = 0


class BinaryGate(Component):
    # Two-input Gate
    # Base class for various logic gates

    def __init__(self, x, y):
        super().__init__(x, y, type(self).__name__, ('', ''), ('',))  # Two inputs & One output

    def evaluate(self):
        (first, second) = self.inputs
        self.outputs[0].state = self.compute(first.state, second.state)

    # update compute function in the specific gates later on


class AND(BinaryGate):

    def compute(self, first, second):
        if first == False or second == False:
            return False
        if first is None or second is None:
            return None
        return True


class OR(BinaryGate):

    def compute(self, first, second):
        if first == True or second == True:
            return True
        if first is None or second is None:
            return None
        return False


class XOR(BinaryGate):
    # One is True, but not both

    def compute(self, first, second):
        if first is None or second is None:
            return None
        return first != second


class NOT(Component):
    # Note this is one input one output

    def __init__(self, x, y):
        super().__init__(x, y, 'NOT', ('',), ('',))

    def evaluate(self):
        state = self.inputs[0].state
        if state is None and self.inputs[0].wires != []: #If not initialized remain False (to check for unstable loops)
            state = False
        self.outputs[0].state = None if state is None else not state



class DFlipFlop(Component):
    # D, CLK, Q

    def __init__(self, x, y):
        super().__init__(x, y, 'D-Flip-Flop', ('D', 'CLK'), ('Q',), width=94, height=64)
        self.storedState = False
        self.previousClock = None
        self.evaluate()

    def sample(self): #Read/Write any changes
        D, CLK = self.inputs
        oldState = self.storedState
        if self.previousClock == False and CLK.state == True:
            self.storedState = D.state
        self.previousClock = CLK.state
        return oldState is not self.storedState

    def evaluate(self):
        self.outputs[0].state = self.storedState


class LED(Component):
    def __init__(self, x, y):
        super().__init__(x, y, 'LED', ('',), width=76)


class sevenSegment(Component):
    # Ranges from 0-9, A-F (hexadecimal)
    # Should have 4 inputs corresponding to 4 bits

    def __init__(self, x, y):
        super().__init__(x, y, '7-Segment', ('1', '2', '4', '8'), width=94, height=110)

    def value(self):
        total = 0
        for i in range(len(self.inputs)):
            val = self.inputs[i].state
            if val is None:
                return None
            if val == True:
                total += 2 ** i  # bit to decimal
        return total


# Input Output ports for CustomIC
class inputPort(Component):
    # Takes in inputs from outside of the circuit

    def __init__(self, x, y, name):
        super().__init__(x, y, name, outputs=('',))


class outputPort(Component):
    # Outputs stuff to outside of the circuit

    def __init__(self, x, y, name):
        super().__init__(x, y, name, ('',))


class customIC(Component):
    # Base class for custom circuits (eg FullAdder)

    def __init__(self, x, y, internalBoard, inputPorts, outputPorts):
        # internalBoard is a CircuitBoard
        # inputPorts, outputPorts are LISTS
        width = max(144, 32 + 9 * len(internalBoard.name))
        height = 48 + 20 * max(len(inputPorts), len(outputPorts))

        inputNames = [port.name for port in inputPorts]
        outputNames = [port.name for port in outputPorts]

        super().__init__(x, y, internalBoard.name, inputNames, outputNames, width, height)
        self.internalBoard = internalBoard
        self.inputPorts = inputPorts
        self.outputPorts = outputPorts

    def evaluate(self):
        for i in range(min(len(self.inputs), len(self.inputPorts))):
            pin = self.inputs[i]
            port = self.inputPorts[i]
            port.outputs[0].state = pin.state

        self.internalBoard.settle()

        for i in range(min(len(self.outputs), len(self.outputPorts))):
            pin = self.outputs[i]
            port = self.outputPorts[i]
            if self.internalBoard.unstable:
                pin.state = None
            else:
                pin.state = port.inputs[0].state


class Wire:
    # Connection from output to single input

    def __init__(self, source, target, routeY=None):
        self.source = source
        self.target = target
        self.routeY = routeY #Horizontal path used when drawing the wire

    @property
    def state(self):
        return self.source.state

    def transfer(self):
        self.target.state = self.state  #Signal Propagation


class CircuitBoard:

    def __init__(self, name='Main Board'):
        self.name = name
        self.components = []
        self.wires = []
        self.unstable = False

    def addComponent(self, comp):
        self.components.append(comp)
        return comp

    def connect(self, source, target, routeY=None):
        # Connects 2 pins through a wire

        if source.kind != 'out' or target.kind != 'in':
            return None  # Wrong pin directions
        if source.parent not in self.components or target.parent not in self.components:
            return None  # Cannot connect
        if target.wires != []:
            return None  # Checks if target input already has a wire attached

        wire = Wire(source, target, routeY)
        self.wires.append(wire)
        source.wires.append(wire)
        target.wires.append(wire)
        return wire

    def removeWire(self, wire):
        self.wires.remove(wire)
        wire.source.wires.remove(wire)
        wire.target.wires.remove(wire)
        wire.target.state = None

    def removeComponent(self, comp):
        for pin in comp.pins:
            for wire in pin.wires[:]:  # Gotta copy the list
                self.removeWire(wire)
        self.components.remove(comp)
        for pin in comp.pins:  # Resets pins to not mess up the circuit board
            pin.state = None

    def boards(self):
        # Gets all circuitboards in a big circuitboard
        result = [self]
        for component in self.components:
            if isinstance(component, customIC):
                result += component.internalBoard.boards()
        return result

    def simulate(self, advanceClocks=False):
        # Changes circuits after one simulation time step
        if advanceClocks:  # Changes signal of clocks if needed
            for board in self.boards():
                for component in board.components:
                    if isinstance(component, Clock):
                        component.tick()

        self.settle()  # Signal Propagation after changing clocks
        changed = False
        for board in self.boards():  # Processes any potential changes to the D-FlipFlops
            for component in board.components:
                if isinstance(component, DFlipFlop) and component.sample():
                    changed = True

        if changed:
            self.settle()  # Signal Propagation

    def relax(self):
        # Propagation of signals across wires & updates components until circuit reaches a steady state
        # (or until max cap is reached to prevent infinite loops)

        pins = []
        for component in self.components:
            pins.extend(component.pins)

        for step in range(len(self.components) + 10):
            before = [pin.state for pin in pins]
            for wire in self.wires:
                wire.transfer()  # Signal Propagation

            for component in self.components:
                component.evaluate()  # Recomputing based on updated signal

            if before == [pin.state for pin in pins]:  # Checks if circuit has stabilized
                return True
        return False

    def settle(self):
        # Propagates signals and checks for oscillation in the circuit
        self.unstable = not self.relax()

        for component in self.components:
            if isinstance(component, customIC) and component.internalBoard.unstable:
                self.unstable = True