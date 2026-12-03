package appcode.ui.title;

import com.rsc_games.velocity.Scene;
import com.rsc_games.velocity.audio.AudioClip;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.sprite.ui.UIButton;
import com.rsc_games.velocity.util.Transform;

public class PlayButton extends UIButton {
    AudioClip select;
    AudioClip hover;
    GregTitle greg;

    public PlayButton(AnchorPoint anchor, Transform transform, String image, String hoverImage, GregTitle greg) {
        super(anchor, transform, "play btn", image, hoverImage);
        this.select = new AudioClip("./resources/title/menu-select-nonfinal.wav", false, 2f);
        this.hover = new AudioClip("./resources/title/menu-hover.wav", false);
        this.transform.setZOrder(10);
        this.greg = greg;
    }

    @Override
    public void clicked() {
        this.select.play();
        Scene.currentScene.moveToPersistence("GregTitle", greg);
        Scene.scheduleSceneLoad("PlayerUILanguageScene");
    }

    @Override
    public void onHover() {
        this.hover.play();
    }

    @Override
    public void onMouseLeave() {

    }
    
}
