package appcode;

import com.rsc_games.velocity.Scene;
import com.rsc_games.velocity.sprite.Sprite;
import com.rsc_games.velocity.util.Transform;

/**
 * Dispatcher: Responsible for loading the correct scene.
 */
public class Dispatcher extends Sprite {
    public Dispatcher() {
        super(new Transform(), "Dispatcher");
    }
    
    @Override
    protected void onTick() {
        // TODO: accept input arguments.
        //Scene.scheduleSceneLoad("PlayerUITitleScene");
        Scene.scheduleSceneLoad("AudienceUITitleScene");
    }
}
