package appcode.audience_ui_scenes;

import appcode.ui.title.CreditsButton;
import appcode.ui.title.GregTitle;
import appcode.ui.title.OptionsButton;
import appcode.ui.title.PlayButton;
import appcode.ui.title.QuitButton;
import appcode.ui.title.SpawnCredits;
import appcode.ui.title.StaticText;
import appcode.ui.title.TitleBanner;

import com.rsc_games.velocity.util.*;
import com.rsc_games.velocity.*;
import com.rsc_games.velocity.sprite.Camera;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;

/**
 * Player UI Title scene. Brings the connection to the other code/parts of the game online
 * and then does title screen things.
 */
public class AudienceUITitleScene extends Scene {
    public AudienceUITitleScene(String name, int uuid) {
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
        GregTitle gregTitle = new GregTitle(AnchorPoint.CENTER, new Transform(Vector2.zero, 0, Vector2.one, -100), 
                    "bg", "./resources/title/big_greg.png", false);

        sprites.add(new TitleBanner(AnchorPoint.TOP_MID));
        sprites.add(new StaticText(AnchorPoint.CENTER, new Transform(new Vector2(-135, 0)), "Waiting for player..."));
        sprites.add(gregTitle);

        sprites.add(new SpawnCredits());

        // TODO: state transition manager for obtaining connections and then playing.
        /* End UI Panel */

        // Camera required for rendering. DO NOT FORGET!
        sprites.add(new Camera(Vector2.zero));
    }
}
