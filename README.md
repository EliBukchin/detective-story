# Detective story
A detective game where LLMs come up with the story. Play as the characters and Judge your deduction!
Have fun!

Talk to the suspects, inspect the items and confer with the experts. Then, make your accusation!

## AI Usage
used Gemini AI as a search engine while writing the code, and to create the loading screen art.

The game itself uses LLMs as an integral part of the experience.
For level generation and for People/Item interactions.

## Note
This is a what if project, don't expect a polished round game. I think It is playable and sometimes fun, but the goal of this project is to get my hands dirty with working with LLM's as characters in a game.

## TODO
 - [x] Add typewriter effect
   - [x] async
 - [x] add new message visuals
 - [x] Add items and forensics
 - [x] Change people lists to grids
 - [x] Game loop
   - [x] Add main menu
   - [x] save/load
   - [x] delete slot
   - [x] victory
   - [x] loss condition
   - [x] move mixer to app
     - [x] add music
   - [x] update on a separate thread
 - [x] restructure case to have detailed timelines for everybody
 - [x] arrow focus
 - [x] redesign items, add evidence room
 - [x] multicolor chat
 - [x] level genenerator, new game
   - [x] level generator
     - [x] character check (chaeck that all keys are present)
     - [x] tts tone     
   - [x] add event generation/simpler events
     - [ ] events that create evidence?
   - [x] multiple victims
   - [x] multiple murderers
   - [x] add level select on new game
 - [x] add character description to room
 - [x] add short item description at chat start
 - [x] output sanitation (snake_case -> name)
 - [x] player progress info
 - [x] settings
   - [x] microphone device
   - [x] playback device
   - [x] audio levels
     - [x] add -2 for input/outpur devices to denote disabled
   - [x] narrator voice
   - [x] working model
   - [x] add to pause menu
 - [x] audio mixer
   - [x] switch to sounddevice
   - [x] tts
     - [x] basic
     - [x] many voices
     - [x] add stop-generation
   - [ ] support stereo
   - [ ] different thread
 - [x] make characters more talkative, but in short
   - [x] update PROMPT for interaction
   - [x] compress
 - [x] change items to have actions + effect predesigned
 - [x] notepad
   - [x] on command
 - [x] chat summary
 - [x] speach to text
 - [x] loading screen
 - [ ] add setup
   - [ ] ollama
   - [ ] tts model
   - [ ] pip dependencies



## voices
https://huggingface.co/rhasspy/piper-voices/tree/main

## UI

### Dialogs
  - Settings Dialog
  - Pause Dialog

### Screens
  - Main Menu
    * Settings
    - Games
  - Games
    - Station
  - Station    
    * Pause Dialog
      - Main menu
    - Investigation Room
    - Evidence Locker
  - Investigation Room
    * Station
  - Evidence Locker
    * Station
    - Item inspection
 