package appcode.ui.title;

import com.rsc_games.velocity.Scene;
import com.rsc_games.velocity.sprite.Sprite;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.util.Transform;
import com.rsc_games.velocity.util.Vector2;

public class SpawnCredits extends Sprite {

    public SpawnCredits() {
        super(new Transform(), "spawn the credits WOWO");
    }
    
    @Override 
    protected void onTick() {
        Scene.currentScene.addSprite(new StaticText(AnchorPoint.LOWER_RIGHT, new Transform(new Vector2(-225, -280)), "Presented by:"));
        Scene.currentScene.addSprite(new StaticText(AnchorPoint.LOWER_RIGHT, new Transform(new Vector2(-250, -210)), "Raine Bond 😈"));
        Scene.currentScene.addSprite(new StaticText(AnchorPoint.LOWER_RIGHT, new Transform(new Vector2(-220 , -160)), "Aaron Thapa"));
        Scene.currentScene.addSprite(new StaticText(AnchorPoint.LOWER_RIGHT, new Transform(new Vector2(-170 , -110)), "Vlad (bg)"));

        Scene.currentScene.addSprite(new StaticText(AnchorPoint.LOWER_RIGHT, new Transform(new Vector2(-310, -60)), "App Version 1.0.0"));
        Scene.currentScene.addSprite(new StaticText(AnchorPoint.LOWER_RIGHT, new Transform(new Vector2(-590, -10)), "Available under the Driver's License"));
        Scene.currentScene.removeSprite(this);
    }
}
