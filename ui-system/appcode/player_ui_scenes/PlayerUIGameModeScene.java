package appcode.player_ui_scenes;

import appcode.ui.title.FreePlayButton;
import appcode.ui.title.GregLoader;
import appcode.ui.title.PracticeButton;
import appcode.ui.title.TitleBanner;

import com.rsc_games.velocity.util.*;
import com.rsc_games.velocity.*;
import com.rsc_games.velocity.sprite.Camera;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;

/**
 * Player UI Title scene. Brings the connection to the other code/parts of the game online
 * and then does title screen things.
 */
public class PlayerUIGameModeScene extends Scene {
    public PlayerUIGameModeScene(String name, int uuid) {
        super(name, uuid);
        sprites.clear();

        /* Add sprites here that need to be added in multiple areas.
         * Keep in mind that these sprites will still need to be added to the scene list.
         */
        /* End of reusable sprite section. */

        /* Add sprites here (in sort order from 0 - array.length) */
        //sprites.add(new LitBGTile(Point.zero, 0f, "Background Tile", "./res/bgtile.png"));
        //sprites.add(new AreaLight(0.25f));
        /* Stop adding sprites here. */

        /* Baked collision data here (written in by hand by developer) */
        /* End baked collision data. */

        /* UI Panel here */
        sprites.add(new TitleBanner(AnchorPoint.TOP_MID));
        sprites.add(new GregLoader());

        sprites.add(new PracticeButton(AnchorPoint.CENTER, new Transform(new Vector2(-215, -100)), 
                    "./resources/title/practice_btn.png", "./resources/title/practice_btn_hover.png"));
        sprites.add(new FreePlayButton(AnchorPoint.CENTER, new Transform(new Vector2(215, -100)), 
                    "./resources/title/free_play_btn.png", "./resources/title/free_play_btn_hover.png"));
        
        // Camera required for rendering. DO NOT FORGET!
        sprites.add(new Camera(Vector2.zero));
    }
}
