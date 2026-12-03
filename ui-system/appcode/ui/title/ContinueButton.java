package appcode.ui.title;

import com.rsc_games.velocity.Scene;
import com.rsc_games.velocity.audio.AudioClip;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.sprite.ui.UIButton;
import com.rsc_games.velocity.util.Transform;

public class ContinueButton extends UIButton {
    AudioClip select;
    AudioClip hover;

    public ContinueButton(AnchorPoint anchor, Transform transform, String image, String hoverImage) {
        super(anchor, transform, "play btn", image, hoverImage);
        this.select = new AudioClip("./resources/title/menu-select-nonfinal.wav", false, 2f);
        this.hover = new AudioClip("./resources/title/menu-hover.wav", false);
        this.transform.setZOrder(10);
    }

    @Override
    public void clicked() {
        this.select.play();
        Scene.currentScene.moveToPersistence("GregTitle", Scene.currentScene.getSprite(GregTitle.class));
        Scene.scheduleSceneLoad("PlayerUIGameModeScene");
    }

    @Override
    public void onHover() {
        this.hover.play();
    }

    @Override
    public void onMouseLeave() {

    }
}
