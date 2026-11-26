# Detective story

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
   - [x] lose condition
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
 - [ ] add short item description at chat start
 - [x] output sanitation (snake_case -> name)
 - [ ] player progress info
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
 - [ ] loading screen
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
 