package appcode.ui.title;

import com.rsc_games.velocity.Scene;
import com.rsc_games.velocity.audio.AudioClip;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.sprite.ui.UIButton;
import com.rsc_games.velocity.util.Transform;

public class FreePlayButton extends UIButton {
    AudioClip hover;
    AudioClip select;

    public FreePlayButton(AnchorPoint anchor, Transform transform, String image, String hoverImage) {
        super(anchor, transform, "options btn", image, hoverImage);
        this.transform.setZOrder(10);
        this.hover = new AudioClip("./resources/title/menu-hover.wav", false);
        this.select = new AudioClip("./resources/title/menu-select-nonfinal.wav", false);
    }

    @Override
    public void clicked() {
        this.select.play();
        Scene.scheduleSceneLoad("PlayerUITopicSelectScene");
    }

    @Override
    public void onHover() {
        this.hover.play();
    }

    @Override
    public void onMouseLeave() {
        
    }
    
}
