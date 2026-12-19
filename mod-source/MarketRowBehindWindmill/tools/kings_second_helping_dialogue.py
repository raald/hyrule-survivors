"""Revision 5 — the people Zelda remembers and the ones she meets again."""


def lines(*cards):
    return tuple(cards)


HOME = {
    'Kit': 'Your Highness, my sister practised her curtsy all morning. May I offer a bow on her behalf?',
    'Eda': 'Welcome home, Your Highness. The ribbon in your book on horses is just where you left it.',
    'Len': 'I knew your step at once, Your Highness. May I see to your travelling shoes?',
    'Mae': 'Forgive me, Your Highness. I had a speech prepared. I’m just so glad to see you home.',
    'Bram': 'Your Highness, it’s a pleasure to put your name back at the head of the supper list.',
    'PantryGuard': 'My daughters send their respects, Your Highness. They’ll be overjoyed to hear you’re home.',
    'Toma': 'Welcome home, Your Highness. May I tempt you with two biscuits? They’re still warm.',
    'HallGuard': 'The night watch kept a light in the window for you, Your Highness. May I tell them the good news?',
    'Tess': 'Two short notes and a long one, Your Highness. A little fanfare to welcome you home.',
    'Rook': 'Your Highness, I trust you’ll forgive a guard for smiling at his post. Welcome home.',
}


EPISODES = {
    'Mare': {
        'Comfort': lines(('Zelda', 'Good girl. Something bad must have happened. You would never leave father behind.')),
    },
    'Kit': {
        'Spice': lines(
            ('Kit', 'Bram gave you a pass? Good. Here’s the packet Toma wants. The Gerudo turned me back twice with it.'),
            ('Kit', 'If one looks your way, get behind a pillar. Wait till she turns her back. That pass is for the kitchen guard.')),
        'GotSpice': lines((None, 'You received the spice packet!')),
        'SpiceAgain': lines(('Kit', 'Still got the packet? Watch the turns into the throne room and out again. They’ve got a woman at each end.')),
        'NeedPass': lines(('Kit', 'Ask Mae in the throne room first. Bram won’t issue a pass without her say-so. I’ll keep the spices here.')),
        'NeedBram': lines(('Kit', 'Mae agreed? Then get your pass from Bram by the grand doors. I’ll wait here with Toma’s spices.')),
        'Delivered': lines(('Kit', 'How did you get past all four without sneezing? I got as far as the first pillar.')),
        'Warning': lines(
            ('Kit', 'Toma asked me to mark a pumpkin for him. I cut a notch in the rind. Before I could put the knife down, it grew back together.'),
            ('Zelda', 'You didn’t eat any.'),
            ('Kit', 'No, Princess. The man from the lake took it away. He’s over by the sofa in the library.'),
            ('Kit', 'I’m all right. You looked as if you needed to hear that.'),
            ('Zelda', 'I did.')),
        'WarningAgain': lines(('Kit', 'The notch grew back together. I’ll swear to it. The scientist’s by the library sofa if you want to ask him.')),
        'Safe': lines(('Kit', 'Toma says I can mark the next one with a bit of string.')),
        'Library': lines(('Kit', 'My little sister can do the sound of the drawbridge chains. I’ve had to carry her over every puddle in town. I’m the bridge.')),
        'Feast': lines(
            ('Kit', 'I promised my sister we’d watch the drawbridge go up tomorrow. Come with us? You can be the bridge for once.'),
            ('Zelda', 'I’d like that.')),
    },
    'Scientist': {
        'Early': lines(('Scientist', 'I’d like Kit’s account before I tell you mine. He’s at the library entrance. Ask him about the pumpkin.')),
        'Deduction': lines(('Scientist', 'Now, what did Kit say happened to the cut he made in the pumpkin?')),
        'Wrong': lines(('Scientist', 'Then why did he come running for me? Think back to the moment he put the knife down.')),
        'Warning': lines(
            ('Scientist', 'Then I was right to burn it. Those pumpkins grow in cursed fields beyond Hyrule. Even the seeds carry the curse.'),
            ('Zelda', 'It was for stew.'),
            ('Scientist', 'Cooking won’t help. A family once shared a pot for supper. By morning there was nobody left to bring in the harvest.'),
            ('Zelda', 'When did it arrive?'),
            ('Scientist', 'Yesterday morning. I found the fruit round the corner outside the castle gate. I burnt the whole lot today, just to be safe.'),
            ('Navi', 'Yesterday... Zelda, if we go back a day, we can get there before he burns it.'),
            ('Zelda', 'Before breakfast, then.')),
        'Repeat': lines(('Scientist', 'There’s nothing left of yesterday’s delivery. If you ever see a cut close like that again, leave the seeds alone.')),
    },
    'Eda': {
        'Warning': lines(('Eda', 'I saved your book about horses. The scientist’s at the table by the sofa. He’s promised me he’s done with fire for today.')),
        'Deliveries': lines(
            ('Eda', 'They’ve taken every map I own. Even the one you drew when you were six.'),
            ('Zelda', 'With the sea monster.'),
            ('Eda', 'That’s the one. They’re looking for your father, dear. Nobody’s going to laugh at a sea monster today.')),
        'Feast': lines(('Eda', 'I found that map you drew when you were six. Your father did like the sea monster. Said it looked just like his uncle.')),
    },
    'Len': {
        'Deliveries': lines(
            ('Len', 'I’ve been mending boots since dawn. Your father’s riders are wearing through the soles faster than I can stitch them.'),
            ('Zelda', 'They’re searching on foot.'),
            ('Len', 'Every ditch. They found his mare by the fruit crates. Out the main doors, then follow the wall round the corner.')),
        'Squeak': lines(
            ('Len', 'When you were little, Princess, you always knew Rook was at the door by the squeak in his left boot.'),
            ('Len', 'I’ve mended that boot a dozen times. He always asks me to leave the squeak.')),
        'Feast': lines(('Len', 'I’ve shod half this hall. I can tell who’s dancing just by the sound of their heels.')),
    },
    'Mae': {
        'History': lines(
            ('Mae', 'The feast is in two days, Princess. I ought to be seeing to the preparations.'),
            ('Mae', 'But look what I found on this shelf! It’s one of the oldest books ever written about the history of Hyrule.'),
            ('Mae', 'Should I even touch it? ...I’ll be very careful.')),
        'Mare': lines(
            ('Mae', 'I was sorting apples outside the gate when something nudged my shoulder. Your father’s mare, bold as brass.'),
            ('Zelda', 'All by herself.'),
            ('Mae', 'I’d been telling your father all about the price of apples for a good minute before I thought to look up.'),
            ('Mae', 'Talon’s fruit is still out there, round the corner by the wall. I’ll have it brought in tomorrow.')),
        'Found': lines(('Mae', 'I put two apples aside for the morning. She can have them both if she brings him back.')),
        'Approval': lines(
            ('Mae', 'Ganondorf sent word this morning. He asks that you receive him tomorrow in your father’s place.'),
            ('Zelda', 'We never told him.'),
            ('Mae', 'That the King’s missing? No. I wrote the invitation myself. It says your father will receive him.'),
            ('Zelda', 'I’ll do it.'),
            ('Mae', 'At the throne, then. Once he’s sworn his oath, you can leave the rest to me.'),
            ('Zelda', 'Let me serve him.'),
            ('Mae', 'You want to help with supper too? Very well. Tell Bram I said yes. He’ll write you a kitchen pass.')),
        'Report': lines(
            ('Mae', 'There you are. How did you get on with Toma?'),
            ('Zelda', 'His stew is ready.'),
            ('Mae', 'One thing, dear. If we’ve had no word by supper tomorrow... shall I lay a place for your father?'),
            ('Zelda', 'Right beside mine.'),
            ('Mae', 'I’ll see to it myself. Off you go, now. I’ll see you at the throne tomorrow.')),
        'Reported': lines(('Mae', 'Your father’s place is beside yours. I won’t let Bram put anyone else there.')),
        'ApprovalAgain': lines(('Mae', 'Bram’s by the grand doors. Tell him I said you could help in the kitchen.')),
        'PassIssued': lines(('Mae', 'Kit took Toma’s spices back to the library. He’s between the shelves. Best fetch them before you head for the kitchen.')),
        'Carrying': lines(('Mae', 'Straight through the festive hall and the storeroom to Toma. Mind the inspectors, dear.')),
        'Feast': lines(('Mae', 'I saved your father his place. Bram tried to take the chair away. Just the once.')),
    },
    'Bram': {
        'First': lines(
            ('Bram', 'I’ve done the seating three times. Every time there’s one chair left over.'),
            ('Zelda', 'Count yourself, Bram.'),
            ('Bram', 'Oh. That will do it. I’m so used to standing.')),
        'Early': lines(('Bram', 'I can write you a kitchen pass if Mae agrees. Ask her first. She’s on the library side of the throne room.')),
        'Pass': lines(
            ('Bram', 'Mae said yes? Splendid. Here’s your kitchen pass.'),
            ('Bram', 'Save yourself a trip. Get the spices from Kit between the library shelves first. Then show your pass at the kitchen door.'),
            ('Bram', 'And mind that dress, Princess.'),
            ('Zelda', 'It washes.')),
        'GotPass': lines((None, 'You received the Kitchen Pass!')),
        'FetchFirst': lines(('Bram', 'Kit’s got the spices in the library. Save yourself a second trip, Princess.')),
        'PassAgain': lines(('Bram', 'The pantry guard’s in the storeroom, just outside the kitchen. Show him your pass.')),
        'Admitted': lines(('Bram', 'Toma’s through the storeroom, in the kitchen. I’ll leave you to it. He chased me out the last time I lifted a lid.')),
        'Ready': lines(('Bram', 'That smells good. Has Mae heard? She’s been wearing a hole in the carpet.')),
        'Finished': lines(('Bram', 'Mae made me write my own name down first this time.')),
        'Expecting': lines(('Bram', 'I’ll keep a place for you, Princess. He’s waiting at the throne.')),
        'Feast': lines(('Bram', 'Here I am, sitting down at my own feast. I keep getting up to see if I need anything.')),
    },
    'PantryGuard': {
        'Closed': lines(('PantryGuard', 'The whole wing is closed until tomorrow, Princess. Bram’s still counting chairs. I don’t think he’s even thought about passes.')),
        'Admit': lines(('PantryGuard', 'Bram’s seal. In you go! The princess herself, helping with supper. My girls will never believe me.')),
        'Admitted': lines(('PantryGuard', 'Go right in, Princess. Toma’s expecting you.')),
        'GetSpice': lines(('PantryGuard', 'I’ll keep the kitchen open for you. Kit had to take the spices back to the library. Look between the shelves.')),
        'NoPass': lines(('PantryGuard', 'Bram issues passes. I need one from him before I can open the kitchen, even for you.')),
        'Feast': lines(('PantryGuard', 'Toma has everything in hand. Go and enjoy yourself, Princess.')),
    },
    'Toma': {
        'First': lines(
            ('Toma', 'I had two biscuits when I came in, Princess.'),
            ('Zelda', 'I was very quiet.'),
            ('Toma', 'I know. That’s why I brought two.')),
        'Agree': lines(
            ('Toma', 'Ah, my spices! Bram says you’ll serve Ganondorf. There’s an apron for you, though I think it’ll drag.'),
            ('Zelda', 'Tie it higher.'),
            ('Toma', 'There. Where would you like to start?'),
            ('Zelda', 'With Ganondorf’s stew.'),
            ('Toma', 'A pot of his own, eh? You season the little one. I’ll feed everybody else from mine.')),
        'FindPumpkin': lines(('Toma', 'We’ll need those pumpkin seeds before we start, Princess.')),
        'FindSpice': lines(('Toma', 'You’ve got the pumpkin seeds. Kit has my spice packet in the library. Mind the inspectors on the way back.')),
        'Private': lines(('Navi', 'The little pot is Ganondorf’s alone. Zelda... what will those seeds do to him?')),
        'Commit': lines(
            ('Zelda', 'I put them in. They won’t kill a man like Ganondorf, but for a little while he’ll barely have the strength to lift his spoon.'),
            ('Navi', 'I’ll stay with you. Come on. Mae’s waiting in the throne room.')),
        'KeepStew': lines(('Toma', 'I’ll keep his pot covered. Tell Mae we’re ready, would you? She’s in the throne room.')),
        'Covered': lines(('Toma', 'Go on, Princess. I can manage the washing up.')),
        'BeforeServing': lines(('Toma', 'I’ve set your bowl opposite his, Princess. Yours came from my pot. His is the only one from yours.')),
        'Feast': lines(('Toma', 'You can hang the apron up, Princess. I’ll see to the rest.')),
    },
    'Nima': {
        'Inspection': lines(('Nima', 'Your steward offered to have that bench moved for me. I asked him who was hiding under it. He hasn’t offered again.')),
    },
    'Suri': {
        'Inspection': lines(('Suri', 'The cook sent a boy through with a covered dish. Empty. He wanted to see if I’d look.')),
    },
    'Vara': {
        'Inspection': lines(
            ('Vara', 'Captain Vara, Princess. My king wants every door checked before he arrives. You’re receiving him tomorrow?'),
            ('Zelda', 'In my father’s place.'),
            ('Vara', 'Then I’ll see you at the throne tomorrow. Until then, no parcels through here. We’ve already sent one lad back twice.')),
        'Audience': lines(('Vara', 'Go on, Princess. He’s waiting for you to receive him.')),
        'Feast': lines(('Vara', 'I’ve spent all day watching doors. If nothing happens for the rest of the evening, I will have done my job.')),
    },
    'Zali': {
        'Inspection': lines(
            ('Zali', 'Do all these shelves have a passage behind them, or just the one with the draught?'),
            ('Zelda', 'Just a loose stone.'),
            ('Zali', 'Good. One less door to watch. Tell the lad with the spices I can still see him when he hides behind a chair.')),
        'Feast': lines(('Zali', 'I thought your guard would be pleased the doors are staying open now. He says it gives him one more thing to watch.')),
    },
    'HallGuard': {
        'AtStores': lines(('HallGuard', 'Through the storeroom for the kitchen, Princess. Back through the festive hall for the throne room.')),
        'First': lines(('HallGuard', 'No news, Princess. We’re keeping the lamps lit in the windows so the King will know which way to ride.')),
        'Deliveries': lines(('HallGuard', 'They’re searching beyond the river now. Maybe get some fresh air to ease your mind, Princess.')),
        'Prep': lines(('HallGuard', 'Bram put a guard outside the kitchen, Princess. He’ll need to see your pass.')),
        'Feast': lines(('HallGuard', 'Still no word of the King. Ganondorf’s kneeling before the throne, Princess. He’s been there a good long while.')),
        'Dinner': lines(('HallGuard', 'He went ahead to the festive hall, Princess. He looked back at that window twice.')),
        'Quiet': lines(('HallGuard', 'It’s a lovely evening, Princess. I can hear the frogs in the courtyard.')),
    },
    'Holt': {
        'Greeting': lines(('Holt', 'Welcome back, Princess! The whole household’s been listening for that gate.')),
        'Deliveries': lines(('Holt', 'Found the King’s mare eating Talon’s apples. Follow the wall round the corner. The fruit’s piled up with the crates.')),
        'Search': lines(('Holt', 'We’ve been out all night, Princess. I wish I had better news. Even the dogs lost the King’s trail at the river.')),
        'Inspection': lines(('Holt', 'Vara asked how many of us were left here while the others searched. I told her I was never much good at sums.')),
        'Feast': lines(('Holt', 'I’ve kept a fresh horse saddled. If anyone finds your father, I’ll get word to you before they’ve rung the bell.')),
    },
    'GateGuard': {
        'Greeting': lines(('GateGuard', 'Good to see you home, Princess! Mind the step. It caught the captain this morning.')),
        'Deliveries': lines(('GateGuard', 'Every rider who came in this morning got the same question. Nobody saw your father ride out.')),
        'Search': lines(('GateGuard', 'No one in town’s to hear a word. If they ask, the King is hunting. I’d give a month’s pay for that to be true.')),
        'Inspection': lines(('GateGuard', 'One of the Gerudo asked which way the King’s horse came in. I thought only the watch knew about that.')),
        'Feast': lines(('GateGuard', 'The captain told us to shut the gate after the last guest. Holt and I have decided there’s one more to come.')),
    },
    'Tess': {
        'Call': lines(
            ('Tess', 'I’ve tried whistling for your father’s mare. Two short notes and a long one. Just the way he does it.'),
            ('Zelda', 'You’re too good, Tess.'),
            ('Tess', 'You mean... oh! He goes flat on the last one. I’ll try it.')),
        'Watch': lines(('Tess', 'I tried your father’s whistle. Went flat on the last note. His mare came right to me. Then she looked over my shoulder.')),
        'Feast': lines(('Tess', 'They asked for the King’s March. I’ll play something else till he gets here. He likes to whistle along.')),
    },
    'Lysa': {
        'Feast': lines(('Lysa', 'Orla sewed gold braid into my collar for tonight. I wish she’d put it on the outside.')),
    },
    'Orla': {
        'Feast': lines(('Orla', 'Look at Lysa. She hasn’t stopped touching that collar all evening. I knew she’d love it.')),
    },
    'Pell': {
        'Feast': lines(('Pell', 'She promised me the next dance. That was three dances ago. I’m beginning to think they can’t hear the music stop.')),
    },
    'Noll': {
        'Feast': lines(('Noll', 'I keep thinking I hear horses coming up the road. It’s Len tapping his foot to the music.')),
    },
    'Sela': {
        'Feast': lines(('Sela', "I can't believe they let him in here. Stupid handsome Ganondorf.")),
    },
    'Impa': {
        'Feast': lines(
            ('Impa', 'I left two riders by the drawbridge. If they find your father, they’ll come straight to me.'),
            ('Impa', 'Come here a moment, child. Let me look at you.')),
    },
    'Audience': {
        'Welcome': lines(
            ('Ganondorf', 'I, Ganondorf, King of the Gerudo, swear fealty to the King of Hyrule...'),
            ('Ganondorf', '...for as long as he sits upon that throne.'),
            ('Zelda', 'That throne is empty.'),
            ('Ganondorf', 'So it is.'),
            ('Zelda', 'Who told you my father was missing?'),
            ('Ganondorf', 'Did you think that window only looked one way, Princess?'),
            ('Zelda', 'You saw us.'),
            ('Ganondorf', 'You and a boy in a green cap. Shall I have my guards bring him in?'),
            ('Zelda', 'Leave him alone.'),
            ('Ganondorf', 'There. For a moment I thought you weren’t afraid of me.'),
            ('Zelda', 'You may rise, Ganondorf. My father’s place at supper is taken. You’ll sit across from me.')),
    },
    'Ganondorf': {
        'Dinner': lines(
            ('Ganondorf', 'I see you’ve kept a place for your father.'),
            ('Zelda', 'Until he comes home.'),
            ('Ganondorf', 'I could send a few of my guards to look for him.'),
            ('Zelda', 'You could tell me where to send mine.'),
            ('Ganondorf', 'When I was a boy, my mother and I walked two days to draw water.'),
            ('Ganondorf', 'I thought that was how far away water was.'),
            ('Ganondorf', 'Then your father brought me to this castle. The first thing he showed me was his fountain.'),
            ('Zelda', 'I used to float little boats in it. Walnut shells, with leaves for sails.'),
            ('Ganondorf', 'I asked him for leave to dig a well on this side of the pass.'),
            ('Ganondorf', 'He said no. Then he gave me a silver cup, and we drank to the peace between our peoples.'),
            ('Zelda', 'He was wrong to refuse you.'),
            ('Ganondorf', 'Will you grant me my well, then, little queen?'),
            ('Zelda', 'Yes. And safe passage to it.'),
            ('Ganondorf', 'Keep it. I want the river.'),
            ('Ganondorf', 'I want the children of Hyrule to walk two days in the dust and come to me begging for a drink.'),
            ('Zelda', 'And when they get there, what will you give them?'),
            ('Ganondorf', 'I kept the cup.'),
            ('Ganondorf', 'Listen to them. On a still night you can hear your music all the way to the pass.'),
            ('Ganondorf', 'How little you hear coming the other way.'),
            ('Zelda', 'Do you see those two dancing?'),
            ('Zelda', 'A rider from Gerudo Fortress fell into the river on her way to Castle Town.'),
            ('Zelda', 'That woman threw her a rope. Her dancing partner was the first to help her pull.'),
            ('Zelda', 'By the time I got there, half of Castle Town was pulling her in.'),
            ('Zelda', 'Not one of them asked whose side she was on. That’s what our peace has given us.'),
            ('Ganondorf', 'A rope and a little kindness. Is that all you think it takes to keep the peace?'),
            ('Zelda', 'No. I know what peace costs.'),
            ('Ganondorf', 'And what has it ever cost you, Princess?'),
            ('Zelda', 'You asked me about the boy at the window.'),
            ('Ganondorf', 'What of him?'),
            ('Zelda', 'His name is Link. I asked him to help me save Hyrule.'),
            ('Zelda', 'He closed his eyes for a moment. When he opened them, seven years had gone by.'),
            ('Zelda', 'I noticed Link never stopped looking at his own hands. Because they were not his hands.'),
            ('Ganondorf', 'I saw a child at that window this morning.'),
            ('Zelda', 'So did I.'),
            ('Zelda', 'I saw him give up his whole childhood so other children could grow up one day at a time.'),
            ('Ganondorf', 'How very like your father. You get your peace. Someone else pays for it.'),
            ('Zelda', 'Yes. I asked him to do it.'),
            ('Zelda', 'I won’t ask him again.'),
            ('Ganondorf', 'Whatever.'),
            ('Ganondorf', 'I must admit one thing. This is excellent stew. Your servants have done well.'),
            ('Zelda', 'Actually, I made this one just for you.'),
            ('Ganondorf', 'I didn’t expect a child to cook so well.'),
            ('Zelda', 'I’m not a child.'),
            ('Ganondorf', 'Is that so?'),
            ('Zelda', 'And I know a monster when I see one.'),
            ('Ganondorf', 'What are you implying, you spoiled little brat?'),
            ('Zelda', 'Your hand is shaking, my lord.'),
            ('Zelda', 'Here. Let me take your spoon.')),
        'Aside': lines(
            ('Impa', 'I followed your father’s tracks to the river. I found his cloak caught in the reeds.'),
            ('Zelda', 'Did you look under the bridge?'),
            ('Impa', 'Yes. How did you know where I’d look?'),
            ('Zelda', 'You made me wait on the bank. You went in three times.'),
            ('Impa', 'I went alone.'),
            ('Zelda', 'The third time you came out, you couldn’t fasten your own cloak. I had to do it for you.'),
            ('Impa', 'Last night I sat by your bed until you fell asleep.'),
            ('Impa', 'How many years has it been since I did that for you?'),
            ('Zelda', 'Seven.'),
            ('Impa', 'And in all that time, did I ever teach you to lie to me?'),
            ('Zelda', 'You taught me to do it well.'),
            ('Impa', 'Then look at me and tell me our guest will leave this hall alive.'),
            ('Zelda', 'He’ll live. I only need a moment when he can’t fight back.'),
            ('Impa', 'And if he wakes before you’re through?'),
            ('Zelda', 'I still want you to tell me I’m doing the right thing.'),
            ('Impa', 'I know. That’s how I know it’s you.'),
            ('Impa', 'This day may go down in history, Zelda. Your father’s men will write whatever you tell them.'),
            ('Zelda', "Let's write our own.")),
        'Spell': lines(
            ('Impa', 'He seems unaffected. What did you do to him?'),
            ('Zelda', 'We have to be patient. He’ll wake up without knowing what I did.'),
            ('Zelda', 'But when the time comes, he’ll know.')),
        'After': lines(('Ganondorf', '...')),
        'Return': lines((None, 'The princess’s plan is complete.')),
    },
}

OPENING = lines(('Navi', 'Ready, Zelda? I’ll be there on the other side.'), ('Zelda', 'Let’s go.'))
ROOK_WARNING = lines(
    ('Rook', 'A word, Princess. See the woman by the shelves?'),
    ('Rook', 'That’s her sixth turn round the library. On the fifth she made me take my boots off.'),
    ('Zelda', 'She’s looking for something.'),
    ('Rook', 'Anything that might harm her king. The Gerudo mean to make this castle the safest place in Hyrule by supper.'),
    ('Rook', 'They’ve already sent Kit back twice for carrying a packet of spices. A kitchen pass won’t save you.'),
    ('Rook', 'So if you’re up to anything I’d rather not hear about... don’t let them see you with that packet.'),
    ('Rook', 'They’ll bring you straight back to me. And then I’ll have to ask.'),
)
ROOK_INTRO = lines(
    ('Rook', 'I’d have woken you if there’d been news, Princess.'),
    ('Zelda', 'Tell me anyway.'),
    ('Rook', 'Your father is still missing. His mare came home alone yesterday morning. We’ve sent riders to every corner of the kingdom.'),
    ('Rook', 'Impa’s out looking for your father. She said she’d bring him home herself.'),
    ('Rook', 'They’ll open the dining wing across the hall tomorrow. If we call off the feast, all Hyrule will know he’s missing.'),
    ('Zelda', 'Ganondorf will know.'),
    ('Rook', 'If he doesn’t already. He’ll be here in two days.'),
    ('Rook', 'Now, Kit’s waiting at the library entrance. Something about a pumpkin. I’ve never seen a man so afraid of a vegetable.'),
)
