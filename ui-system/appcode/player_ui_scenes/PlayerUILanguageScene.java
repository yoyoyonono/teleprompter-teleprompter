package appcode.player_ui_scenes;

import appcode.ui.ViewableImage;
import appcode.ui.title.BlankButton;
import appcode.ui.title.ContinueButton;
import appcode.ui.title.GregLoader;
import appcode.ui.title.TitleBanner;

import com.rsc_games.velocity.util.*;
import com.rsc_games.velocity.*;
import com.rsc_games.velocity.sprite.Camera;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;

/**
 * Player UI Title scene. Brings the connection to the other code/parts of the game online
 * and then does title screen things.
 */
public class PlayerUILanguageScene extends Scene {
    public PlayerUILanguageScene(String name, int uuid) {
        super(name, uuid);
        sprites.clear();

        /* Add sprites here that need to be added in multiple areas.
         * Keep in mind that these sprites will still need to be added to the scene list.
         */
        /* End of reusable sprite section. */

        /* Add sprites here (in sort order from 0 - array.length) */
        /* Stop adding sprites here. */

        /* Baked collision data here (written in by hand by developer) */
        /* End baked collision data. */

        /* UI Panel here */
        sprites.add(new TitleBanner(AnchorPoint.TOP_MID));
        sprites.add(new GregLoader());
        sprites.add(new ViewableImage(AnchorPoint.TOP_MID, new Transform(new Vector2(0, 175), 0, Vector2.one, 10), "lang sel", "./resources/title/language_select_banner.png"));
        sprites.add(new ContinueButton(AnchorPoint.CENTER, new Transform(new Vector2(-500, -100)), "./resources/title/lang_english.png", "./resources/title/lang_english_hover.png"));
        sprites.add(new BlankButton(AnchorPoint.CENTER, new Transform(new Vector2(0, -100)), "./resources/title/lang_japanese.png", "./resources/title/lang_japanese_hover.png"));
        sprites.add(new BlankButton(AnchorPoint.CENTER, new Transform(new Vector2(500, -100)), "./resources/title/lang_french.png", "./resources/title/lang_french_hover.png"));
        sprites.add(new BlankButton(AnchorPoint.CENTER, new Transform(new Vector2(0, 50)), "./resources/title/lang_espanol.png", "./resources/title/lang_espanol_hover.png"));
        /* End UI Panel */

        // Camera required for rendering. DO NOT FORGET!
        sprites.add(new Camera(Vector2.zero));
    }
}
