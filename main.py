from game.game import Game

name = input("What is your name: ")

game = Game(name)
if not game.load_level("case01"):
    print("Failed to load level")
    exit(-1)


print("people")
people = game.get_characters()
for p in people:
    print(p)

while 1:
    talking_to = game.get_talking_to()
    if talking_to:
        print(" => talking to: ", people[talking_to])
    q = input(":: ")
    if q.startswith(">"):
        game.speak_to(q[1:].strip())
    else:
        print(">>> ", game.talk(q))
