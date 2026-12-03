package appcode.ui.title;

import com.rsc_games.velocity.Scene;
import com.rsc_games.velocity.audio.AudioClip;
import com.rsc_games.velocity.sprite.ui.AnchorPoint;
import com.rsc_games.velocity.sprite.ui.UIButton;
import com.rsc_games.velocity.util.Transform;
import com.rsc_games.velocity.util.Vector2;

public class CreditsButton extends UIButton {
    AudioClip select;
    AudioClip hover;
    boolean creditsShown;

    public CreditsButton(AnchorPoint anchor, Transform transform, String image, String hoverImage) {
        super(anchor, transform, "credits btn", image, hoverImage);
        this.transform.setZOrder(10);
        this.select = new AudioClip("./resources/title/menu-select-nonfinal.wav", false);
        this.hover = new AudioClip("./resources/title/menu-hover.wav", false);
    }

    // TODO: implement
    // TODO: vlad wants credit for the bg picture
    @Override
    public void clicked() {
        this.select.play();

        if (creditsShown)
            return;

        Scene.currentScene.addSprite(new SpawnCredits());

        creditsShown = true;
    }

    @Override
    public void onHover() {
        this.hover.play();
    }

    @Override
    public void onMouseLeave() {
        
    }
    
}
