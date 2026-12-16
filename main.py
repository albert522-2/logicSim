#TO DO: Finish preset file, edit main with preset and improve readability

from cmu_graphics import *
from models import *
import ui_helpers as ui
from presets import *
from time import monotonic

PALETTE = (('Switch', Switch), ('Clock', Clock), ('AND', AND), ('OR', OR),
           ('NOT', NOT), ('XOR', XOR), ('D Flip-Flop', DFlipFlop), ('LED', LED),
           ('7-Segment', sevenSegment), ('Full Adder', makeFullAdderChip))

DEMOS = (('Full Adder', makeFullAdder), ('4-Bit Counter', makeCounter),
         ('Unstable Loop', makeUnstableLoop))

DEMO_HINTS = ('Toggle A, B, or Cin; double-click the Full Adder to see its inner circuitry',
              'Goes from 0 - 9, A - F (Hexadecimal)',
              'Delete the wire on top to fix the issue')

BOARD_HINT = 'Choose a component to place it, drag from an output pin to an input pin'


def onAppStart(app):
    app.title = 'Simulator'
    app.stepsPerSecond = 30
    app.mousePos = (0,0)
    loadBoard(app, '1')

def currentBoard(app):
    return app.boardStack[-1]

def resetGesture(app):
    #Clears drag states of mouse
    app.wireSource = None
    app.dragPart = None
    app.palettePress = None

def resetTools(app):
    #Clears everything
    resetGesture(app)
    app.selected = None
    app.placement = None
    app.armedIndex = None
    app.lastChip = None
    app.lastChipClick = 0

def loadBoard(app, key):
    #Resets workspace to either a preset board or a blank circuit board
    if key in ('1', '2', '3'): #Preset
        index = int(key) - 1
        app.boardStack = [DEMOS[index][1]()]
        app.notice = DEMO_HINTS[index]
    else:
        app.boardStack = [CircuitBoard()]
        app.notice = BOARD_HINT
    app.demoKey = key
    resetTools(app)

def armComponent(app, index):
    #Runs when a component button in sidebar is clicked
    resetTools(app)
    name, makeComponent = PALETTE[index]
    app.placement = makeComponent(0, 0)
    app.armedIndex = index #Pass into drawSidebar to highlight button
    app.palettePress = True #Tracks if mouse clicks on palette button
    app.notice = f'Click canvas to place {name} or drag from palette.'

def placeComponent(app, x, y):
    #Places component near mouse position
    component = app.placement #Retrived from armComponent call
    component.x, component.y = ui.snappedPosition(app, component, x, y) #Snap to grid
    currentBoard(app).addComponent(component) #Adds to board
    resetTools(app)
    app.selected = component
    app.notice = f'Placed {component.name}.'
    app.boardStack[0].simulate()

def openChip(app, component):
    #Show internal workings of customICs
    if isinstance(component, customIC):
        app.boardStack.append(component.internalBoard)
        resetTools(app)
        app.notice = f'Viewing live chip circuit, click a breadcrumb to go back.'

def showAncestor(app, index):
    #Slices board stack when breadcrumb index is clicked
    if index < len(app.boardStack) - 1:
        app.boardStack = app.boardStack[:index + 1]
        resetTools(app)
        app.notice = BOARD_HINT

def pickItem(board, x, y):
    component = ui.componentAt(board, x, y)
    return component if component is not None else ui.wireAt(board, x, y) #Fall back

def deleteItem(app, item):
    if item is None:
        return
    board = currentBoard(app)
    if isinstance(item, Wire):
        board.removeWire(item)
        app.notice = 'Deleted wire.'
    else:
        board.removeComponent(item)
        app.notice = f'Deleted {item.name} and its connected wires.'
    resetTools(app)
    app.boardStack[0].simulate()

def pressSidebar(app, x, y):
    #Checks which button is pressed in the left sidebar
    for i in range(len(PALETTE)): #Logic gates, etc
        if ui.within(x, y, ui.paletteBox(i)):
            armComponent(app, i)
            return
    for j in range(len(DEMOS)): #Presets
        if ui.within(x, y, ui.demoBox(j)):
            loadBoard(app, str(j + 1))
            return
    if ui.within(x, y, ui.newBoardBox()): #New board button
        loadBoard(app, 'n')

def pressCanvas(app, x, y):
    #Checks if pressed on canvas
    if app.placement is not None: #Placing component
        placeComponent(app, x, y)
        return
    
    board = currentBoard(app)
    app.wireSource = ui.pinAt(board, x, y, 'out') #Drawing wire from out pin
    if app.wireSource is not None:
        app.selected = None
        app.lastChip = None
        return
    app.selected = pickItem(board, x, y)
    if app.selected is not app.lastChip: #In case of double clicks
        app.lastChip = None
    if app.selected is not None and not isinstance(app.selected, Wire):
        app.dragPart = app.selected
        app.pressPoint = (x, y)
        centerX, centerY = ui.componentCenter(app.dragPart)
        app.dragOffset = (x - centerX, y - centerY) #Doesn't jump center on mouse pointer when dragging
        app.dragMoved = False #Update if moving component

def onMousePress(app, mouseX, mouseY, button = 0):
    #Press some location
    app.mousePos = (mouseX, mouseY)
    if button == 2 and ui.onCanvas(app, mouseX, mouseY): #Right click
        deleteItem(app, pickItem(currentBoard(app), mouseX, mouseY))
    if button != 0: #Only left clicks
        return
    resetGesture(app)
    crumb = ui.breadcrumbAt(app, mouseX, mouseY)
    if crumb is not None: #Breadcrumb
        showAncestor(app, crumb)
    elif ui.onCanvas(app, mouseX, mouseY): #Canvas
        pressCanvas(app, mouseX, mouseY)
    elif mouseX < ui.SIDEBAR and mouseY >= ui.HEADER: #Left sidebar
        pressSidebar(app, mouseX, mouseY)

def onMouseMove(app, mouseX, mouseY):
    #Moving mouse
    app.mousePos = (mouseX, mouseY)
    if app.placement is not None and ui.onCanvas(app, mouseX, mouseY): #Updating placement preview for selected placement
        app.placement.x, app.placement.y = ui.snappedPosition(app, app.placement, mouseX, mouseY)

def movePart(app, x, y):
    #Moving component
    pressX, pressY = app.pressPoint
    if (x - pressX) ** 2 + (y - pressY) ** 2 >= 5 ** 2: #Drags certain distance away
        app.dragMoved = True
    if app.dragMoved:
        offsetX, offsetY = app.dragOffset
        part = app.dragPart
        part.x, part.y = ui.snappedPosition(app, part, x - offsetX, y - offsetY)

def onMouseDrag(app, mouseX, mouseY, buttons=None):
    if buttons is not None and 0 not in buttons: #Not left click
        return
    onMouseMove(app, mouseX, mouseY)
    if app.dragPart is not None:
        movePart(app, mouseX, mouseY)

def finishWire(app, x, y):
    #Connects wire from pin to target
    board = currentBoard(app)
    target = ui.pinAt(board, x, y, 'in') if ui.onCanvas(app, x, y) else None
    if target is None:
        app.notice = 'Drag from an output pin to an input pin to connect a wire.'
        return
    wire = board.connect(app.wireSource, target)
    if wire is None:
        app.notice = 'That input already has a wire. Delete it before connecting a new one.'
        return
    app.notice = 'Wire connected.'
    app.boardStack[0].simulate()

def finishPart(app, x, y):
    movePart(app, x, y)
    part = app.dragPart
    if app.dragMoved:
        app.lastChip = None
    elif isinstance(part, Switch):
        part.toggle()
        state = 'High' if part.outputs[0].state else 'Low'
        app.notice = f'{part.name} is {state}.'
        app.boardStack[0].simulate()
    elif isinstance(part, customIC):
        now = monotonic()
        if app.lastChip is part and now - app.lastChipClick <= 0.35: #Double click
            openChip(app, part)
        else:
            app.lastChip = part
            app.lastChipClick = now
            app.notice = f'Double-click {part.name} or press I to inspect.'

def onMouseRelease(app, mouseX, mouseY, button=0):
    onMouseMove(app, mouseX, mouseY)
    if button != 0:
        return
    if app.wireSource is not None:
        finishWire(app, mouseX, mouseY)
    elif app.dragPart is not None:
        finishPart(app, mouseX, mouseY)
    elif app.palettePress and ui.onCanvas(app, mouseX, mouseY):
        placeComponent(app, mouseX, mouseY)
    resetGesture(app)

def onKeyPress(app, key):
    key = key.lower()
    if key in ('1', '2', '3', 'n'):
        loadBoard(app, key)
    elif key == 'i':
        openChip(app, app.selected)
    elif key in ('backspace', 'delete'):
        deleteItem(app, app.selected)
    elif key == 'escape':
        if app.placement is not None or app.wireSource is not None:
            resetTools(app)
            app.notice = BOARD_HINT
        elif len(app.boardStack) > 1:
            showAncestor(app, len(app.boardStack) - 2)
        else:
            resetTools(app)
            app.notice = BOARD_HINT

def onStep(app):
    app.boardStack[0].simulate(advanceClocks=True)


def drawBoard(app):
    board = currentBoard(app)
    for wire in board.wires:
        ui.drawWire(wire, wire is app.selected)
    for component in board.components:
        ui.drawComponent(component, component is app.selected)
    x, y = app.mousePos
    if ui.onCanvas(app, x, y):
        if app.wireSource is not None:
            target = ui.pinAt(board, x, y, 'in')
            if target is not None and target.wires:
                target = None
            ui.drawWirePreview(app.wireSource, x, y, target)
        elif app.placement is not None:
            ui.drawComponent(app.placement, selected=True)


def redrawAll(app):
    ui.drawCanvas(app)
    drawBoard(app)
    ui.drawSidebar(app, [name for name, make in PALETTE], [name for name, make in DEMOS],
                   app.armedIndex, app.demoKey)
    ui.drawHeader(app)
    ui.drawFooter(app, app.notice)
    if currentBoard(app).unstable:
        ui.drawUnstableWarning(app)


if __name__ == '__main__':
    runApp(width=1240, height=764)