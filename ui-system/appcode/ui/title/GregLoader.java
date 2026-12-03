package appcode.ui.title;

import com.rsc_games.velocity.Scene;
import com.rsc_games.velocity.sprite.Sprite;
import com.rsc_games.velocity.util.Transform;

public class GregLoader extends Sprite {

    public GregLoader() {
        super(new Transform(), "greg");
    }
    
    @Override 
    protected void onTick() {
        Scene.currentScene.restoreFromPersistence("GregTitle");
        Scene.currentScene.removeSprite(this);
    }
}
